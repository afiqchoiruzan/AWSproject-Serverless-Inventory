# Design Brief — Cloud Inventory Management API

**Nama:** Muhammad Afiq Mirza Choiruzan  
**NIU:** 537942  
**Mata Kuliah:** Komputasi Awan (AWS Cloud Computing — Individual Project Week 12)  
**Use Case:** Inventory Management System  
**Chosen Track:** Track C | Serverless (`Amazon API Gateway + AWS Lambda + Amazon DynamoDB`)

---

## 1. Latar Belakang & Pemilihan Track

Sistem manajemen inventaris membutuhkan API CRUD yang responsif untuk mencatat stok barang masuk dan keluar, namun tidak selalu menerima trafik konstan selama 24 jam.

**Alasan memilih Track C (Serverless):**
1. **Efisiensi Kredit AWS Learner Lab:** Model *pay-per-request* pada API Gateway, Lambda, dan DynamoDB On-Demand tidak membebani kredit saat sistem sedang *idle* (berbeda dengan EC2 atau RDS MySQL yang menagih per jam selama aktif).
2. **Operasional Ringan:** Tidak memerlukan manajemen OS, *patching* server, maupun konfigurasi NAT Gateway/VPC yang kompleks.
3. **Kesiapan Ekspansi Multi-Track:** Endpoint RESTful dari track ini dapat dengan mudah diintegrasikan di tahap lanjutan dengan container service (Track B: `EC2 + Docker + ECR`) untuk *reporting/alerting* atau database relasional (Track A: `RDS MySQL`) untuk *audit log* transaksi.

---

## 2. Arsitektur Solusi

```mermaid
flowchart LR
    Client["Client (Browser / curl / Postman)"] -->|"HTTPS (TLS 1.2+)"| APIGW["Amazon API Gateway<br/>(HTTP API / REST API)"]
    APIGW -->|"Invoke (Lambda Proxy)"| Lambda["AWS Lambda<br/>Python 3.12 (inventory-crud-fn)"]
    Lambda -->|"PutItem / GetItem / Scan<br/>UpdateItem / DeleteItem"| DDB[("Amazon DynamoDB<br/>Table: InventoryItems<br/>PK: item_id (String)")]
    Lambda -.->|"Write Execution Logs"| CW["Amazon CloudWatch Logs"]
    IAM["IAM Role: LabRole<br/>(AWS Learner Lab)"] -.->|"Execution & DynamoDB<br/>Permissions"| Lambda

    classDef aws fill:#1a2b49,stroke:#38bdf8,color:#ffffff,stroke-width:1.5px;
    classDef sec fill:#2d1f3d,stroke:#f59e0b,color:#ffffff,stroke-width:1.5px;
    class APIGW,Lambda,DDB,CW aws;
    class IAM sec;
```

### Aliran Data & Request (Data Flow)
1. **Client** mengirimkan permintaan HTTP (`POST`, `GET`, `PUT`, `DELETE`) melalui HTTPS ke endpoint **Amazon API Gateway**.
2. **API Gateway** memvalidasi rute dan meneruskan payload event (*Lambda Proxy Integration*) ke **AWS Lambda**.
3. **AWS Lambda** mem-parsing `httpMethod`/`routeKey`, `pathParameters`, dan JSON body, lalu menjalankan operasi ke tabel **Amazon DynamoDB (`InventoryItems`)** menggunakan AWS SDK (`boto3`).
4. **DynamoDB** mengembalikan hasil operasi ke Lambda, yang kemudian diformat menjadi respons JSON (`statusCode`, `headers`, `body`) kembali ke Client.
5. Seluruh log eksekusi dan error dicatat secara otomatis ke **Amazon CloudWatch Logs** untuk keperluan *monitoring* dan *debugging*.

### Keamanan & IAM
- **Transport Security:** Seluruh komunikasi antara Client dan API Gateway dienkripsi menggunakan HTTPS (TLS).
- **IAM & Least Privilege:** Pada lingkungan AWS Learner Lab, Lambda menggunakan `LabRole` yang sudah memiliki izin eksekusi Lambda, penulisan log ke CloudWatch, serta akses CRUD ke DynamoDB. Pada lingkungan produksi, izin ini dipersempit hanya untuk aksi `dynamodb:PutItem`, `dynamodb:GetItem`, `dynamodb:Scan`, `dynamodb:UpdateItem`, dan `dynamodb:DeleteItem` pada ARN tabel `InventoryItems`.

---

## 3. Data Entity

Entitas tunggal yang dikelola adalah **`InventoryItem`** pada tabel DynamoDB `InventoryItems`:

| Atribut | Tipe | Keterangan |
| :--- | :--- | :--- |
| `item_id` | `String` | **Partition Key (PK)**, UUID/kode unik barang (mis. `INV-001`) |
| `name` | `String` | Nama barang (mis. `Logitech Wireless Mouse`) |
| `category` | `String` | Kategori barang (mis. `Electronics`) |
| `quantity` | `Number` | Jumlah stok tersedia (`>= 0`) |
| `unit_price` | `Number` | Harga satuan dalam Rupiah |
| `updated_at` | `String` | Timestamp ISO-8601 terakhir diubah |

---

## 4. Spesifikasi 4 Endpoint CRUD

| Operasi | Method & Route | Request Body (Contoh) | Respons Sukses |
| :--- | :--- | :--- | :--- |
| **Create** | `POST /items` | `{"item_id": "INV-001", "name": "Mouse", "category": "Electronics", "quantity": 10, "unit_price": 150000}` | `201 Created` + objek item |
| **Read** | `GET /items` & `GET /items/{item_id}` | — | `200 OK` + daftar item / detail 1 item (`404` jika tidak ditemukan) |
| **Update** | `PUT /items/{item_id}` | `{"quantity": 8, "unit_price": 155000}` | `200 OK` + atribut terbaru (`404` jika tidak ditemukan) |
| **Delete** | `DELETE /items/{item_id}` | — | `200 OK` + pesan konfirmasi (`404` jika tidak ditemukan) |
