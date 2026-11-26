# Cloud Inventory API — AWS Serverless Project (Track C)

Proyek individu mata kuliah Komputasi Awan: perancangan arsitektur solusi cloud dan konfigurasi awal infrastruktur menggunakan **AWS Learner Lab**.

- **Nama / NIU:** Muhammad Afiq Mirza Choiruzan / `537942`
- **GitHub Repository:** https://github.com/afiqchoiruzan/AWSproject-Serverless-Inventory
- **Use Case:** Inventory Management (`InventoryItem`)
- **Chosen Track:** Track C — Serverless (`Amazon S3 + Amazon API Gateway + AWS Lambda + Amazon DynamoDB`)
- **Runtime:** Python 3.12

## Arsitektur Solusi (Track C — Serverless)

![Architecture Diagram — Track C Serverless Inventory Management API](docs/architecture-diagram.jpg)

## Struktur Repositori

```text
.
├── docs/
│   ├── architecture-diagram.jpg # Diagram arsitektur solusi
│   ├── design-brief.md          # Design brief (1–2 halaman) & diagram arsitektur
│   └── deployment-plan.md       # Panduan setup AWS Learner Lab & checklist evidence
├── evidence/
│   └── README.md                # Panduan pengumpulan screenshot & output uji konektivitas
├── frontend/
│   └── index.html               # Web UI statis untuk di-host di Amazon S3
├── infra/
│   └── template.yaml            # CloudFormation IaC (DynamoDB + Lambda URL + S3)
├── scripts/
│   ├── deploy.sh                # Script idempoten re-deploy Lambda + Function URL + S3
│   └── test-e2e.sh              # Uji otomatis 5 operasi CRUD via curl
├── src/
│   └── lambda_function.py       # Starter code AWS Lambda handler (4 operasi CRUD)
├── tests/
│   └── test_lambda.py        # Unit test lokal (tanpa koneksi AWS)
├── requirements.txt
└── README.md
```

## Ringkasan Endpoint CRUD

| Operasi | Method & Path | Deskripsi |
| :--- | :--- | :--- |
| **Create** | `POST /items` | Menambahkan item inventaris baru |
| **Read** | `GET /items` / `GET /items/{item_id}` | Mengambil daftar item atau detail 1 item |
| **Update** | `PUT /items/{item_id}` | Memperbarui stok atau detail item |
| **Delete** | `DELETE /items/{item_id}` | Menghapus item dari tabel |

## Pengujian Lokal

```bash
python -m unittest discover -s tests -v
```

## Dokumen Terkait

- [Design Brief & Architecture Diagram](docs/design-brief.md)
- [AWS Learner Lab Deployment Plan](docs/deployment-plan.md)
- [AWS Evidence Checklist](evidence/README.md)
