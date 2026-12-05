# Cloud Inventory Management System (AWS Track C - Serverless)

Proyek individu mata kuliah Komputasi Awan: perancangan arsitektur, deployment di AWS Academy Sandbox (`us-east-1`), serta pengujian fungsionalitas, persistensi data, keamanan, dan failure/recovery.

- **Nama:** Muhammad Afiq Mirza Choiruzan
- **NIU:** 537942
- **Use Case:** Inventory Management (`InventoryItem`)
- **Track:** Track C (Serverless)
- **Repository:** https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory
- **Video Demo:** [537942_MuhammadAfiqMirzaChoiruzan_CC.mp4](https://drive.google.com/file/d/15l9ZDdRYZsOZCXGxYAoO9EI_eGrbeY7b/view?usp=drivesdk)

## Arsitektur Akhir (As-Built)

![As-Built Architecture](docs/architecture-as-built.jpg)

### Layanan AWS yang Digunakan

| Layanan | Konfigurasi | Fungsi |
| :--- | :--- | :--- |
| Amazon S3 | Static Website Hosting (`index.html`, public read-only) | Hosting frontend web statis |
| AWS Lambda Function URL | HTTPS + CORS (`content-type`, `x-api-key`) | Entrypoint HTTPS publik untuk API |
| AWS Lambda | `inventory-crud-fn` (Python 3.12, 128 MB) | Backend CRUD, validasi input, `/health`, dan cek `X-API-Key` |
| Amazon DynamoDB | Tabel `InventoryItems` (PK: `item_id`, On-Demand) | Penyimpanan data inventaris persisten |
| AWS IAM | `LabRole` + resource-based policy Lambda | Izin akses Lambda ke DynamoDB dan CloudWatch |
| Amazon CloudWatch Logs | `/aws/lambda/inventory-crud-fn` | Log eksekusi, error, dan akses yang ditolak |

### Alasan Pemilihan Layanan (Trade-Offs)
- **Serverless + DynamoDB On-Demand vs EC2/RDS:** Dipilih agar budget AWS Learner Lab tidak terpakai saat aplikasi idle. Trade-off-nya ada cold start singkat sekitar 250-350 ms saat request pertama, dan DynamoDB tidak mendukung query SQL `JOIN`.
- **Lambda Function URL vs API Gateway:** Di lingkungan AWS Academy Cloud Foundations Sandbox, aksi `apigateway:POST` dibatasi oleh policy IAM. Lambda Function URL dipakai sebagai alternatif resmi AWS yang sudah mendukung HTTPS, path routing, dan CORS. Trade-off-nya tidak ada throttling per-route atau WAF bawaan seperti API Gateway.

## Daftar Endpoint API

Endpoint baca (`GET`) terbuka publik, sedangkan endpoint tulis (`POST`, `PUT`, `DELETE`) membutuhkan header `X-API-Key` saat environment variable `API_KEY` aktif di Lambda.

| Method | Path | X-API-Key | Keterangan | Status |
| :--- | :--- | :---: | :--- | :--- |
| `GET` | `/` | Tidak | Info API dan daftar endpoint | `200` |
| `GET` | `/health` | Tidak | Cek koneksi live ke DynamoDB | `200` / `503` |
| `POST` | `/items` | Ya | Tambah item baru | `201` / `400` / `401` / `409` |
| `GET` | `/items` | Tidak | Ambil semua item | `200` / `503` |
| `GET` | `/items/{item_id}` | Tidak | Ambil detail 1 item | `200` / `404` |
| `PUT` | `/items/{item_id}` | Ya | Update data/stok item | `200` / `400` / `401` / `404` |
| `DELETE` | `/items/{item_id}` | Ya | Hapus item | `200` / `401` / `404` |

## Struktur Folder

```text
.
├── docs/
│   ├── architecture-as-built.jpg  # Diagram arsitektur akhir (as-built)
│   ├── architecture-diagram.jpg   # Diagram rancangan awal
│   ├── design-brief.md            # Design brief proyek
│   └── deployment-plan.md         # Panduan deployment manual
├── evidence/                      # Screenshot dan log hasil pengujian AWS
├── frontend/
│   └── index.html                 # Web UI statis untuk S3
├── infra/
│   └── template.yaml              # Template CloudFormation
├── scripts/
│   ├── deploy.sh                  # Deploy otomatis Lambda + Function URL + S3
│   ├── test-full.sh               # Uji CRUD, persistence, security, dan failure/recovery
│   ├── test-e2e.sh                # Uji ringkas 5 operasi CRUD
│   └── cleanup.sh                 # Hapus resource AWS setelah selesai
├── src/
│   └── lambda_function.py         # Kode utama AWS Lambda (Python 3.12)
├── tests/
│   └── test_lambda.py             # Unit test lokal
├── requirements.txt
└── README.md
```

## Langkah Deployment (AWS CloudShell)

1. **Buat tabel DynamoDB** (CloudShell Tab 1 menggunakan kredensial `awsstudent` dari menu `Details -> Show`):
   ```bash
   unset AWS_SESSION_TOKEN AWS_CONTAINER_CREDENTIALS_FULL_URI
   export AWS_ACCESS_KEY_ID="<ACCESS_KEY>"
   export AWS_SECRET_ACCESS_KEY="<SECRET_KEY>"
   export AWS_DEFAULT_REGION="us-east-1"

   aws dynamodb create-table \
     --table-name InventoryItems \
     --attribute-definitions AttributeName=item_id,AttributeType=S \
     --key-schema AttributeName=item_id,KeyType=HASH \
     --billing-mode PAY_PER_REQUEST
   aws dynamodb wait table-exists --table-name InventoryItems
   ```

2. **Deploy Lambda, Function URL, dan S3 Frontend** (CloudShell Tab 2 dengan role bawaan `voclabs`):
   ```bash
   git clone https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory.git
   cd AWSproject-Serverless-Inventory
   API_KEY="isi-api-key-anda" bash scripts/deploy.sh
   ```

## Pengujian

- **Unit test lokal:**
  ```bash
  python -m unittest discover -s tests -v
  ```
- **Pengujian live di AWS** (fungsionalitas, negative test, persistensi setelah cold start, keamanan `401`/`403`, dan failure/recovery `503` -> `200`):
  ```bash
  bash scripts/test-full.sh "<LAMBDA_FUNCTION_URL>" "<API_KEY>" "<S3_BUCKET_NAME>"
  ```
  Hasil pengujian tersimpan di folder `evidence/`.

## Cleanup

Setelah selesai pengujian dan demo, hapus resource AWS:
```bash
bash scripts/cleanup.sh
```
Lalu akhiri sesi lewat tombol **End Lab** di portal AWS Academy Sandbox (otomatis membersihkan sisa resource di akun Sandbox).
