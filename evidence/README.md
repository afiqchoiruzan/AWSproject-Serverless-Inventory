# AWS Evidence Checklist

Simpan seluruh bukti screenshot dan output pengujian konektivitas AWS Learner Lab di folder ini sebelum dikumpulkan:

1. `01-dynamodb-table.png` — Screenshot tabel `InventoryItems` berstatus **Active** di AWS Console.
2. `02-lambda-config-test.png` — Screenshot fungsi `inventory-crud-fn` menggunakan `LabRole` beserta hasil **Test Event** (`StatusCode: 201`).
3. `03-lambda-function-url.png` — Screenshot konfigurasi **Lambda Function URL** (HTTPS + CORS) di AWS Console/CloudShell.
4. `04-curl-connectivity-output.txt` — Output pengujian `curl` untuk `POST`, `GET`, `GET/{id}`, `PUT`, dan `DELETE` (sudah tersimpan di folder ini).
5. `05-cloudwatch-logs.png` — Screenshot log eksekusi Lambda di **CloudWatch Logs** sebagai bukti request benar-benar diproses di AWS.
6. `06-s3-frontend.png` — Screenshot bucket **Amazon S3** (Static Website Hosting) dan tampilan halaman web `index.html` yang berhasil memuat/mengubah data dari API Gateway.
