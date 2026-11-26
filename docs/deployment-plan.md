# AWS Learner Lab Deployment Plan (Track C)

Panduan ini disusun untuk melakukan provisioning infrastruktur awal di **AWS Learner Lab** secara hemat kredit serta menghasilkan bukti konektivitas (*AWS Evidence*).

> **Catatan Budget:** Track C menggunakan layanan serverless (*pay-per-request*). Pastikan tidak membuat EC2/RDS tambahan kecuali diperlukan, dan selalu pantau kredit pada panel AWS Learner Lab.

---

## Tahap 1 — Persiapan Lingkungan AWS Learner Lab
1. Login ke **AWS Academy Learner Lab** dan klik **Start Lab** hingga indikator berubah menjadi hijau.
2. Klik **AWS** untuk membuka AWS Management Console (pastikan region konsisten, misalnya `us-east-1`).

## Tahap 2 — Buat Tabel Amazon DynamoDB
1. Buka layanan **DynamoDB** → **Tables** → **Create table**.
2. Isi konfigurasi:
   - **Table name:** `InventoryItems`
   - **Partition key:** `item_id` (tipe `String`)
   - **Table settings:** Pilih **Customize settings** → **Read/write capacity settings** → **On-demand** (paling hemat untuk trafik pengujian).
3. Klik **Create table** dan tunggu hingga status menjadi **Active**.

## Tahap 3 — Buat Fungsi AWS Lambda
1. Buka layanan **AWS Lambda** → **Create function** → **Author from scratch**.
2. Isi konfigurasi:
   - **Function name:** `inventory-crud-fn`
   - **Runtime:** `Python 3.12`
   - **Execution role:** Pilih **Use an existing role** → pilih **`LabRole`**.
3. Di tab **Code**, salin isi dari [`src/lambda_function.py`](../src/lambda_function.py) ke `lambda_function.py`, lalu klik **Deploy**.
4. Di tab **Configuration** → **Environment variables**, tambahkan:
   - Key: `TABLE_NAME`, Value: `InventoryItems`
5. **Uji Konektivitas Awal (Lambda Test):**
   - Buat *Test Event* dengan payload:
     ```json
     {
       "httpMethod": "POST",
       "path": "/items",
       "body": "{\"item_id\":\"INV-001\",\"name\":\"USB-C Hub\",\"category\":\"Accessories\",\"quantity\":15,\"unit_price\":250000}"
     }
     ```
   - Jalankan **Test** dan pastikan mengembalikan status `201`.

## Tahap 4 — Buat Amazon API Gateway (HTTP API)
1. Buka layanan **API Gateway** → **Create API** → **HTTP API** → **Build**.
2. **Integrations:** Tambahkan **Lambda**, pilih fungsi `inventory-crud-fn`, beri nama API `inventory-api`.
3. **Configure routes:** Tambahkan 5 route berikut yang semuanya mengarah ke `inventory-crud-fn`:
   - `POST /items`
   - `GET /items`
   - `GET /items/{item_id}`
   - `PUT /items/{item_id}`
   - `DELETE /items/{item_id}`
4. Gunakan stage `$default` (auto-deploy aktif) dan klik **Create**.
5. **Aktifkan CORS (agar frontend S3 bisa memanggil API):**
   - Buka menu **CORS** di API Gateway `inventory-api` → **Configure**.
   - `Access-Control-Allow-Origin`: `*`
   - `Access-Control-Allow-Methods`: `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS`
   - `Access-Control-Allow-Headers`: `Content-Type`
   - Klik **Save**.
6. Catat **Invoke URL** (contoh: `https://abc123xyz.execute-api.us-east-1.amazonaws.com`).

## Tahap 5 — Pengujian End-to-End (`curl`)

Ganti `<INVOKE_URL>` dengan Invoke URL dari API Gateway:

```bash
# 1. Create
curl -i -X POST "<INVOKE_URL>/items" \
  -H "Content-Type: application/json" \
  -d '{"item_id":"INV-002","name":"Mechanical Keyboard","category":"Electronics","quantity":5,"unit_price":650000}'

# 2. Read All & Read One
curl -i "<INVOKE_URL>/items"
curl -i "<INVOKE_URL>/items/INV-002"

# 3. Update
curl -i -X PUT "<INVOKE_URL>/items/INV-002" \
  -H "Content-Type: application/json" \
  -d '{"quantity":12}'

# 4. Delete
curl -i -X DELETE "<INVOKE_URL>/items/INV-002"
```

## Tahap 6 — Host Frontend Statis di Amazon S3
1. Buka layanan **S3** → **Create bucket**:
   - **Bucket name:** unik secara global (mis. `inventory-ui-537942`).
   - Pada **Block Public Access settings for this bucket**, hilangkan centang **Block all public access** (dan centang konfirmasi di bawahnya) agar website statis bisa dibuka publik.
2. Upload file [`frontend/index.html`](../frontend/index.html) ke dalam bucket tersebut.
3. Buka tab **Properties** → gulir ke **Static website hosting** → **Edit** → **Enable**, isi **Index document:** `index.html`, lalu **Save changes**.
4. Buka tab **Permissions** → **Bucket policy** → **Edit**, tempel policy berikut (ganti `<NAMA-BUCKET>` dengan nama bucket Anda):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Sid": "PublicReadGetObject",
         "Effect": "Allow",
         "Principal": "*",
         "Action": "s3:GetObject",
         "Resource": "arn:aws:s3:::<NAMA-BUCKET>/*"
       }
     ]
   }
   ```
5. Buka **Bucket website endpoint** dari tab **Properties**, tempel **Invoke URL** API Gateway Anda ke kolom input di halaman web, lalu uji Create/Read/Update/Delete langsung dari browser!
