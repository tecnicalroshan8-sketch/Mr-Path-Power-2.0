MR PATH POWER WEBSITE PACKAGE
=============================

Is package mein Flask based web-app ka starter version hai. Dashboard, patient registration, doctor master, test master, billing/test entry, result entry aur A4 premium print report shamil hain. Existing SQLite catalog/database bhi saath hai.

LOCAL COMPUTER PAR TEST:
1. Python 3.10+ install karein.
2. Is folder mein terminal/CMD kholkar: pip install -r requirements.txt
3. Windows CMD: set ADMIN_PASSWORD=ApnaStrongPassword
4. set SECRET_KEY=KoiLambaRandomSecret
5. python app.py
6. Browser mein http://127.0.0.1:5000 kholen.

Default login (sirf local testing): admin / 123
Internet par publish karne se pehle ADMIN_PASSWORD ko strong password se set karna zaroori hai.

RENDER PAR DEPLOY:
1. ZIP extract karke folder ko apne private GitHub repository mein upload karein.
2. Render.com par New > Blueprint select karke repository connect karein.
3. render.yaml service create karega. ADMIN_PASSWORD ko ek strong password se set karein.
4. Deploy complete hone par Render ek public HTTPS URL dega.

IMPORTANT LIMITATIONS / CLINICAL SAFETY:
- Yeh initial web conversion/starter build hai, fully audited production LIS nahi.
- Existing database mein test catalog/parameter templates hain; ranges ko local analyzer, reagent, age/sex aur lab policy ke mutabik qualified pathologist se verify karein.
- Direct analyzer ASTM/HL7 connection, multi-user roles, audit trail, secure password management/change-password UI, automated backups, regulatory/security audit abhi implement nahi hain.
- Real patient/health data public demo ya unsecured deployment par upload na karein. Deploy se pehle security review, HTTPS, strong credentials, access control, backup/restore aur privacy compliance zaroori hai.
- SQLite persistent disk is configured for Render; ek hi app instance use karein. Multi-user/scale ke liye managed PostgreSQL aur proper access control recommended.
