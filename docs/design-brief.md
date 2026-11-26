# Design Brief — Cloud Inventory Management API

**Nama:** Muhammad Afiq Mirza Choiruzan  
**NIU:** 537942  
**Mata Kuliah:** Komputasi Awan (AWS Cloud Computing — Individual Project Week 12)  
**GitHub Repository:** https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory  
**Use Case:** Inventory Management System  
**Chosen Track:** Track C | Serverless (`Amazon S3 + Amazon API Gateway + AWS Lambda + Amazon DynamoDB`)

---

## 1. Latar Belakang & Pemilihan Track

Sistem manajemen inventaris membutuhkan API CRUD yang responsif beserta antarmuka web ringan untuk mencatat stok barang masuk dan keluar, namun tidak selalu menerima trafik konstan selama 24 jam.

**Alasan memilih Track C (Serverless):**
1. **Efisiensi Kredit AWS Learner Lab:** Model *pay-per-request* pada API Gateway, Lambda, DynamoDB On-Demand, serta S3 Static Website Hosting tidak membebani kredit saat sistem sedang *idle* (berbeda dengan EC2 atau RDS MySQL yang menagih per jam selama aktif).
2. **Operasional Ringan:** Tidak memerlukan manajemen OS, *patching* server, maupun konfigurasi NAT Gateway/VPC yang kompleks.
3. **Kesiapan Ekspansi:** Endpoint RESTful dari track ini mudah diintegrasikan di tahap lanjutan dengan layanan lain bila dibutuhkan.

---

## 2. Arsitektur Solusi

![Architecture Diagram — Track C Serverless Inventory Management API](architecture-diagram.jpg)

```mermaid
flowchart LR
    User["User Browser"] -->|"HTTP (Static Web)"| S3["Amazon S3<br/>(Static Website: index.html)"]
    User -->|"HTTPS API Calls<br/>(CORS Enabled)"| APIGW["Amazon API Gateway<br/>(HTTP API)"]
    APIGW -->|"Invoke (Lambda Proxy)"| Lambda["AWS Lambda<br/>Python 3.12 (inventory-crud-fn)"]
    Lambda -->|"PutItem / GetItem / Scan<br/>UpdateItem / DeleteItem"| DDB[("Amazon DynamoDB<br/>Table: InventoryItems<br/>PK: item_id (String)")]
    Lambda -.->|"Write Execution Logs"| CW["Amazon CloudWatch Logs"]
    IAM["IAM Role: LabRole<br/>(AWS Learner Lab)"] -.->|"Execution & DynamoDB<br/>Permissions"| Lambda

    classDef aws fill:#1a2b49,stroke:#38bdf8,color:#ffffff,stroke-width:1.5px;
    classDef sec fill:#2d1f3d,stroke:#f59e0b,color:#ffffff,stroke-width:1.5px;
    class S3,APIGW,Lambda,DDB,CW aws;
    class IAM sec;
```

### Aliran Data & Request (Data Flow)
1. **User Browser** memuat halaman web statis (`index.html`) dari **Amazon S3 (Static Website Hosting)**.
2. Dari halaman web tersebut (atau langsung via `curl`/Postman), client mengirimkan permintaan HTTP (`POST`, `GET`, `PUT`, `DELETE`) melalui HTTPS ke endpoint **Amazon API Gateway**.
3. **API Gateway** memvalidasi rute dan meneruskan payload event (*Lambda Proxy Integration*) ke **AWS Lambda**.
4. **AWS Lambda** mem-parsing `httpMethod`/`routeKey`, `pathParameters`, dan JSON body, lalu menjalankan operasi ke tabel **Amazon DynamoDB (`InventoryItems`)** menggunakan AWS SDK (`boto3`).
5. **DynamoDB** mengembalikan hasil operasi ke Lambda, yang kemudian diformat menjadi respons JSON (`statusCode`, `headers` termasuk CORS, `body`) kembali ke Client.
6. Seluruh log eksekusi dan error dicatat secara otomatis ke **Amazon CloudWatch Logs** untuk keperluan *monitoring* dan *debugging*.

### Keamanan & IAM
- **Transport Security:** Seluruh komunikasi API dienkripsi menggunakan HTTPS (TLS).
- **Adaptasi Lingkungan Sandbox:** Pada lingkungan *AWS Academy Cloud Foundations Sandbox* yang digunakan, kebijakan IAM membatasi aksi `apigateway:POST` (baik pada role `voclabs` maupun user `awsstudent`). Sebagai solusi serverless resmi yang tetap menyediakan HTTPS endpoint, routing `/items` & `/items/{item_id}`, serta CORS, digunakan **AWS Lambda Function URL** (`https://s2s3kxl3qd5qcspdq37d4pz5da0vcxwk.lambda-url.us-east-1.on.aws`) dengan izin `lambda:InvokeFunctionUrl` + `lambda:InvokeFunction` (`AuthType: NONE`), sedangkan pembuatan tabel DynamoDB dilakukan menggunakan kredensial CLI `awsstudent`.
- **IAM & Least Privilege:** Fungsi Lambda `inventory-crud-fn` berjalan menggunakan **`LabRole`** untuk izin eksekusi, penulisan log ke CloudWatch Logs, dan operasi CRUD ke tabel DynamoDB `InventoryItems`. Pada lingkungan produksi, izin ini dipersempit hanya ke ARN tabel `InventoryItems`.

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
