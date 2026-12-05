# Cloud Inventory Management System — AWS Serverless Project (Track C)

Proyek individu akhir mata kuliah **Komputasi Awan**: perancangan arsitektur, deployment pada **AWS Learner Lab / Sandbox**, serta evaluasi fungsionalitas, persistensi data, keamanan, dan pemulihan sistem (*failure/recovery*).

- **Nama / NIU:** Muhammad Afiq Mirza Choiruzan / `537942`
- **GitHub Repository:** https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory
- **Use Case:** Inventory Management (`InventoryItem`)
- **Chosen Track:** Track C — Serverless
- **Video Demo (3–5 Menit):** [537942_MuhammadAfiqMirzaChoiruzan_CC.mp4 (Google Drive)](https://drive.google.com/file/d/15l9ZDdRYZsOZCXGxYAoO9EI_eGrbeY7b/view?usp=drivesdk)

---

## 1. Arsitektur Akhir (*As-Built Architecture*)

![As-Built Architecture — Serverless Inventory Management System](docs/architecture-as-built.jpg)

### Daftar Layanan AWS yang Digunakan

| Layanan AWS | Resource / Konfigurasi | Peran dalam Sistem |
| :--- | :--- | :--- |
| **Amazon S3** | Static Website Hosting (`index.html`, Public Read-Only) | Menyajikan antarmuka web statis (*frontend*) terpisah dari backend. |
| **AWS Lambda Function URL** | HTTPS Endpoint + CORS (`content-type`, `x-api-key`) | Entrypoint HTTPS publik untuk routing `/`, `/health`, `/items`, `/items/{item_id}`. |
| **AWS Lambda** | `inventory-crud-fn` (Python 3.12, 128 MB) | Backend stateless untuk logika CRUD, validasi, health check, dan verifikasi `X-API-Key`. |
| **Amazon DynamoDB** | Tabel `InventoryItems` (PK: `item_id`, `PAY_PER_REQUEST`) | Penyimpanan NoSQL persisten untuk entitas `InventoryItem`. |
| **AWS IAM** | `LabRole` + Resource-Based Policy Lambda | Memberikan izin eksekusi Lambda, akses DynamoDB, dan logging ke CloudWatch. |
| **Amazon CloudWatch Logs** | `/aws/lambda/inventory-crud-fn` | Pencatatan log eksekusi, metrik durasi, serta log error keamanan/kegagalan. |

### Alasan Pemilihan Layanan & *Trade-Offs*
- **Serverless vs EC2/Containers:** Beban kerja inventaris bersifat *event-driven* dan tidak selalu menerima trafik 24 jam. Model *pay-per-request* menghilangkan biaya *idle* pada budget AWS Learner Lab, dengan *trade-off* berupa *cold start* singkat (~250–350 ms) pada request pertama.
- **DynamoDB On-Demand vs RDS MySQL:** Entitas tunggal `InventoryItem` diakses berdasarkan *key* (`item_id`), sehingga NoSQL key-value lebih cepat, otomatis *scalable*, dan tanpa biaya instance database per jam (*trade-off*: tidak mendukung SQL `JOIN` kompleks).
- **Lambda Function URL vs API Gateway:** Pada lingkungan *AWS Academy Cloud Foundations Sandbox*, kebijakan IAM membatasi aksi `apigateway:POST`. Lambda Function URL menjadi alternatif serverless resmi AWS yang tetap menyediakan HTTPS TLS, routing path, dan CORS tanpa biaya tambahan (*trade-off*: tidak memiliki fitur *throttling* per-route atau WAF bawaan seperti API Gateway).

---

## 2. Daftar Endpoint API

Operasi baca (`GET`) bersifat publik, sedangkan operasi tulis (`POST`, `PUT`, `DELETE`) dilindungi header **`X-API-Key`** ketika environment variable `API_KEY` dikonfigurasi di Lambda.

| Method | Path | Auth (`X-API-Key`) | Deskripsi | Kode Status |
| :--- | :--- | :---: | :--- | :--- |
| `GET` | `/` | Tidak | Informasi layanan & daftar endpoint | `200` |
| `GET` | `/health` | Tidak | Health check koneksi live ke DynamoDB | `200` / `503` |
| `POST` | `/items` | **Ya** | Menambah item inventaris baru | `201` / `400` / `401` / `409` |
| `GET` | `/items` | Tidak | Mengambil seluruh daftar item | `200` / `503` |
| `GET` | `/items/{item_id}` | Tidak | Mengambil detail 1 item berdasarkan ID | `200` / `404` |
| `PUT` | `/items/{item_id}` | **Ya** | Memperbarui stok/atribut item | `200` / `400` / `401` / `404` |
| `DELETE` | `/items/{item_id}` | **Ya** | Menghapus item dari DynamoDB | `200` / `401` / `404` |

---

## 3. Struktur Repositori

```text
.
├── docs/
│   ├── architecture-as-built.jpg  # Diagram arsitektur akhir (as-built)
│   ├── architecture-diagram.jpg   # Diagram rancangan awal Week 12
│   ├── design-brief.md            # Design brief solusi
│   ├── deployment-plan.md         # Panduan deployment manual
│   └── video-demo-script.md       # Panduan rekaman video demo (3–5 menit)
├── evidence/                      # Bukti screenshot & output pengujian
├── frontend/
│   └── index.html                 # Web UI statis di Amazon S3 (dengan Health & X-API-Key)
├── infra/
│   └── template.yaml              # Template CloudFormation IaC
├── scripts/
│   ├── deploy.sh                  # Deploy otomatis idempoten (Lambda + Function URL + S3)
│   ├── test-full.sh               # Uji lengkap: CRUD, Persistence, Security, Failure/Recovery
│   ├── test-e2e.sh                # Uji ringkas 5 operasi CRUD
│   └── cleanup.sh                 # Pembersihan seluruh resource AWS
├── src/
│   └── lambda_function.py         # Backend AWS Lambda (Python 3.12)
├── tests/
│   └── test_lambda.py             # Unit test lokal (CRUD, Health, Security, Failure)
├── requirements.txt
└── README.md
```

---

## 4. Langkah Deployment (AWS Sandbox / CloudShell)

> **Keamanan Kredensial:** Jangan pernah menyimpan Access Key, Secret Key, atau `API_KEY` secara hardcoded di dalam kode atau repository Git.

### Tahap A — Buat Tabel DynamoDB (CloudShell Tab 1 — `awsstudent`)
```bash
unset AWS_SESSION_TOKEN AWS_CONTAINER_CREDENTIALS_FULL_URI
export AWS_ACCESS_KEY_ID="<AWSSTUDENT_ACCESS_KEY>"
export AWS_SECRET_ACCESS_KEY="<AWSSTUDENT_SECRET_KEY>"
export AWS_DEFAULT_REGION="us-east-1"

aws dynamodb create-table \
  --table-name InventoryItems \
  --attribute-definitions AttributeName=item_id,AttributeType=S \
  --key-schema AttributeName=item_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST
aws dynamodb wait table-exists --table-name InventoryItems
```

### Tahap B — Deploy Lambda, Function URL & S3 Frontend (CloudShell Tab 2 — `voclabs`)
```bash
git clone https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory.git
cd AWSproject-Serverless-Inventory
API_KEY="pilih-api-key-anda" bash scripts/deploy.sh
```
Script akan mencetak `LAMBDA_FUNCTION_URL` dan `S3_WEBSITE_URL`.

---

## 5. Pengujian (Fungsionalitas, Persistensi, Keamanan & Failure/Recovery)

### Unit Test Lokal
```bash
python -m unittest discover -s tests -v
```

### Pengujian Live di AWS (4 Skenario Lengkap)
Jalankan dari CloudShell Tab 2 (`voclabs`) dan simpan log hasilnya ke file bukti:
```bash
bash scripts/test-full.sh "<LAMBDA_FUNCTION_URL>" "<API_KEY>" "<S3_BUCKET_NAME>" | tee evidence/07-full-evaluation-output.txt
```
Pengujian mencakup:
1. **API Functionality & Negative Tests:** `GET /health`, `POST`, `409` duplicate, `400` negative quantity, `GET/{id}`, `PUT`.
2. **Persistence Test:** Memaksa *cold-start / container recycle* pada Lambda melalui pembaruan konfigurasi lalu memverifikasi data tetap utuh di DynamoDB.
3. **Security Test:** Penolakan `401 Unauthorized` untuk `POST`/`DELETE` tanpa atau dengan `X-API-Key` salah, serta penolakan `403 Forbidden` pada percobaan `PUT` anonim ke bucket S3 publik.
4. **Failure & Recovery Test:** Simulasi gangguan database (`TABLE_NAME=NonExistentTable`) → `/health` mengembalikan `503 Service Unavailable` & tercatat di CloudWatch Logs → pemulihan `TABLE_NAME=InventoryItems` → `/health` kembali `200 OK` dan data tetap utuh.

---

## 6. Langkah Cleanup (Wajib Setelah Demo & Pengujian)

Untuk menghapus seluruh resource AWS (Lambda Function URL, fungsi Lambda, bucket S3, dan tabel DynamoDB):
```bash
bash scripts/cleanup.sh
```
Jika penghapusan tabel DynamoDB ditolak oleh role `voclabs`, jalankan perintah berikut di CloudShell Tab 1 (`awsstudent`):
```bash
aws dynamodb delete-table --table-name InventoryItems
```
Terakhir, klik **End Lab** pada portal AWS Academy Sandbox.
