# ER diagram

![ERD](ERD.png)

```mermaid
erDiagram
  PATIENT ||--o{ PATIENT_XREF : has
  PATIENT ||--o{ APPOINTMENT : has
  PATIENT ||--o{ VISIT : has
  PATIENT ||--o{ ADMISSION : has
  DEPARTMENT ||--o{ DOCTOR : has
  DEPARTMENT ||--o{ APPOINTMENT : has
  DEPARTMENT ||--o{ VISIT : has
  DEPARTMENT ||--o{ DEPARTMENT_HISTORY : has
  DOCTOR ||--o{ APPOINTMENT : has
  APPOINTMENT ||--o{ VISIT : has
  VISIT ||--o{ LAB_ORDER : has
  VISIT ||--o{ PRESCRIPTION : has
  VISIT ||--o{ BILL : has
  VISIT ||--o{ ADMISSION : has
  PRESCRIPTION ||--o{ PHARMACY_DISPENSING : has
  BILL ||--o{ PAYMENT : has
```
