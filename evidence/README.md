# AWS Evidence Checklist

Simpan seluruh bukti screenshot dan output pengujian konektivitas AWS Learner Lab di folder ini sebelum dikumpulkan:

1. `01-dynamodb-table.png` — Screenshot tabel `InventoryItems` berstatus **Active** di AWS Console.
2. `02-lambda-config-test.png` — Screenshot fungsi `inventory-crud-fn` menggunakan `LabRole` beserta hasil **Test Event** (`StatusCode: 201`).
3. `03-api-gateway-routes.png` — Screenshot daftar 5 route CRUD di **API Gateway** dan **Invoke URL**.
4. `04-curl-connectivity-output.txt` (atau screenshot terminal) — Output pengujian `curl` untuk `POST`, `GET`, `PUT`, dan `DELETE`.
5. `05-cloudwatch-logs.png` — Screenshot log eksekusi Lambda di **CloudWatch Logs** sebagai bukti request benar-benar diproses di AWS.
