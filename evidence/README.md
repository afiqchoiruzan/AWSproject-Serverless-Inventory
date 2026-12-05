# AWS Testing & Evaluation Evidence

Seluruh bukti deployment, pengujian fungsionalitas, persistensi data, keamanan, dan *failure/recovery* pada **AWS Academy Sandbox (`us-east-1`)**:

1. `01-dynamodb-table.png` — Tabel Amazon DynamoDB `InventoryItems` berstatus **ACTIVE** (`PAY_PER_REQUEST`) dan verifikasi ARN `LabRole`.
2. `02-lambda-config-test.jpg` — Deployment AWS Lambda `inventory-crud-fn` (Python 3.12, `LabRole`) dan uji invoke `POST /items` (`201 Created`).
3. `03-lambda-function-url.jpg` — Konfigurasi AWS Lambda Function URL (HTTPS + CORS) dan uji live `GET /items`.
4. `04-curl-connectivity-output.txt` — Output pengujian 5 operasi CRUD (`POST`, `GET`, `GET/{id}`, `PUT`, `DELETE`) dan ringkasan CloudWatch Logs.
5. `05-cloudwatch-logs.jpg` — Log eksekusi Lambda pada Amazon CloudWatch Logs (`/aws/lambda/inventory-crud-fn`).
6. `06-s3-frontend.png` — Tampilan antarmuka web statis di Amazon S3 Static Website Hosting yang terhubung live ke DynamoDB.
7. `07-full-evaluation-output.txt` — Log teks lengkap 4 suite pengujian (`scripts/test-full.sh`): Functionality/Negative Tests (`200`, `201`, `400`, `409`), Data Persistence (cold-start recycle), Security (`401` tanpa/salah `X-API-Key`, `403` S3 anonymous `PUT`), dan Failure/Recovery (`503` → pulih `200`).
8. `08-eval-functionality.jpg` — Screenshot CloudShell hasil Uji Fungsionalitas & Negative Tests.
9. `09-eval-persistence-security-recovery.jpg` — Screenshot CloudShell hasil Uji Persistensi, Keamanan (`401`/`403`), dan Failure/Recovery (`503` → `200`).
