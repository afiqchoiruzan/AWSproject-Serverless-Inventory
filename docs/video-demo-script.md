# Panduan & Naskah Video Demo (Durasi 3–5 Menit)

**Target:** Memenuhi rubrik *Demo & Understanding (10 poin)* secara ringkas, jelas, dan tepat waktu (**4 menit ideal**).

---

## Persiapan Sebelum Rekam
1. Buka 4 tab browser siap klik:
   - **Tab 1:** GitHub Repo (`https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory`) — tampilkan Diagram *As-Built* di README.
   - **Tab 2:** Live S3 Web UI (`http://<BUCKET>.s3-website-us-east-1.amazonaws.com`) — sudah diisi Lambda Function URL & `X-API-Key`.
   - **Tab 3:** AWS Management Console (DynamoDB, Lambda, CloudWatch Logs, S3).
   - **Tab 4:** AWS CloudShell (`voclabs`) — siap menjalankan `scripts/test-full.sh`.
2. Pastikan **tidak ada** Access Key / Secret Key terlihat di layar saat merekam!

---

## Alur Rekaman (Total ~4 Menit)

### Menit 0:00 – 0:50 | Pembukaan, Arsitektur & Trade-Offs (Tab 1: GitHub README)
- Perkenalkan diri: *"Halo, saya Muhammad Afiq Mirza Choiruzan (NIU 537942). Ini adalah demo proyek Komputasi Awan Track C Serverless untuk sistem manajemen inventaris."*
- Tunjukkan **Diagram As-Built** dan jelaskan alurnya: **Amazon S3 (Static Web)** → **AWS Lambda Function URL (HTTPS + CORS)** → **AWS Lambda Python 3.12 (`LabRole`)** → **Amazon DynamoDB (`InventoryItems`)** + **CloudWatch Logs**.
- Jelaskan **2 Trade-Offs utama**:
  1. Memilih **Serverless + DynamoDB On-Demand** dibanding EC2/RDS agar hemat kredit AWS Learner Lab (tidak ada biaya *idle*), dengan *trade-off* adanya *cold start* singkat.
  2. Memakai **Lambda Function URL** sebagai alternatif API Gateway karena kebijakan IAM Sandbox membatasi `apigateway:POST`, tetap mendukung HTTPS, routing, dan CORS.

### Menit 0:50 – 2:00 | Live Demo Aplikasi & Security (Tab 2: S3 Web UI)
- Klik **Cek Health** → tunjukkan status hijau `Health OK: database=connected`.
- Kosongkan kolom **API Key** → coba tambah item → tunjukkan error **`401 Unauthorized`** (bukti keamanan write endpoints!).
- Masukkan **API Key** yang benar → tambah item baru (`INV-001` atau `INV-002`) → data langsung muncul di tabel.
- Klik **Ubah Stok** (`PUT`) dan tunjukkan stok berubah secara *real-time*.

### Menit 2:00 – 3:10 | Walkthrough AWS Console (Tab 3: AWS Console)
- **DynamoDB:** Tunjukkan tabel `InventoryItems` (On-Demand) → klik *Explore table items* untuk membuktikan data yang baru dibuat di S3 Web UI benar-benar tersimpan persisten.
- **AWS Lambda:** Buka `inventory-crud-fn` → tunjukkan Runtime `Python 3.12`, Execution Role `LabRole`, Environment Variables (`TABLE_NAME`, `API_KEY`), dan **Function URL** + CORS.
- **Amazon S3:** Buka bucket `inventory-ui-537942-...` → tunjukkan `index.html`, Static Website Hosting aktif, dan Bucket Policy read-only (`s3:GetObject`).
- **CloudWatch Logs:** Tunjukkan log eksekusi (`START`, `REPORT`, serta log `[SECURITY_DENIED]` / `[HEALTH_ERROR]`).

### Menit 3:10 – 4:15 | Persistence, Failure/Recovery & Cleanup (Tab 4: CloudShell)
- Tunjukkan output `bash scripts/test-full.sh`:
  - **Persistence Test:** Lambda di-*recycle* (*cold start*), lalu `GET /items/INV-100` membuktikan data tetap utuh di DynamoDB.
  - **Security Test:** `401` tanpa `X-API-Key` & `403` saat `PUT` anonim ke S3.
  - **Failure & Recovery Test:** `TABLE_NAME` diubah ke `NonExistentTable` → `/health` mengembalikan `503 Service Unavailable` → dikembalikan ke `InventoryItems` → `/health` pulih `200 OK` dan data tetap utuh.
- Tutup dengan menyebutkan langkah **Cleanup** (`bash scripts/cleanup.sh` + **End Lab**) agar tidak ada biaya berjalan setelah demo selesai.
