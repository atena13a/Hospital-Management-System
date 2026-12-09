# Security Review - Hospital Management System

## 1. User Roles

- Admin: Full access to the system.
- Doctor: Access to assigned patient records.
- Nurse: Access to patient care information.
- Patient: Access to their own medical records.

## 2. Sensitive Endpoints

- POST /register
- POST /login
- GET /patients
- POST /patients
- PUT /patients/{id}
- DELETE /patients/{id}

## 3. Security Risks

1. Unauthorized Access
2. Weak Passwords
3. Data Leakage
4. Privilege Escalation
5. SQL Injection

## 4. Security Solutions

- Implement secure authentication.
- Use role-based access control.
- Hash passwords securely.
- Protect sensitive patient information.
- Validate and sanitize user inputs.
- Use parameterized SQL queries.

## Conclusion

The Hospital Management System must protect
patient information through secure authentication,
authorization, and data protection mechanisms.
