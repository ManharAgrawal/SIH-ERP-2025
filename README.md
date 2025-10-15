# 🎓 SIH-ERP-2025

A comprehensive ERP system for Smart India Hackathon focused on student management, admission workflow, hostel allotment, and integrated payment gateway.

## ✨ Features

### 🎯 Core Functionality
- **Student Management** - Complete student profile and data management
- **Staff Management** - Staff profiles with department and designation tracking
- **Admission Workflow** - 3-step admission process (Entrance Exam → Video Interview → Counseling)
- **Hostel Allotment** - Smart eligibility-based hostel application system
- **Payment Integration** - Razorpay payment gateway with transaction tracking
- **Email Notifications** - Automatic emails for all major actions
- **API Documentation** - Interactive Swagger UI and ReDoc

### 🔐 Security
- JWT Authentication with token refresh and blacklisting
- Role-based access control (Student, Staff, Admin)
- Secure payment verification with HMAC signature
- CORS configuration for API access

### 📊 Admission Workflow
1. Student registers and submits admission form
2. Admin evaluates entrance exam (pass/fail)
3. Admin evaluates video interview (pass/fail)
4. Admin evaluates counseling (pass/fail)
5. If all 3 steps passed → Student eligible for hostel
6. Student applies for hostel and pays fees

### 🏠 Hostel Eligibility
Students can apply for hostel **only if**:
- ✅ Entrance exam passed
- ✅ Video interview passed
- ✅ Counseling passed

If not qualified → System shows: **"You are not qualified for hostel"**

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL
- Gmail account (for email notifications)
- Razorpay account (for payments)

### Installation

```bash
# 1. Clone repository
cd /home/dell/ProjectWithManhar/SIH-ERP-PYTHON/SIH_ERP

# 2. Create virtual environment
python -m venv env
source env/bin/activate  # Linux/Mac
# OR
env\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 5. Run migrations
python manage.py makemigrations
python manage.py migrate

# 6. Create superuser
python manage.py createsuperuser

# 7. Start server
python manage.py runserver
```

### Access Points
- **API Base**: http://127.0.0.1:8000/api/
- **Admin Panel**: http://127.0.0.1:8000/admin/
- **Swagger Docs**: http://127.0.0.1:8000/swagger/
- **ReDoc**: http://127.0.0.1:8000/redoc/

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | Complete API reference with examples |
| [SETUP_GUIDE.md](SETUP_GUIDE.md) | Detailed installation and configuration |
| [QUICK_REFERENCE.md](QUICK_REFERENCE.md) | Quick command reference |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Testing with cURL and Postman |
| [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) | Technical implementation details |

## 🔑 API Endpoints

### Authentication
- `POST /api/users/register/` - Register new user
- `POST /api/users/login/` - Login and get JWT token

### Students
- `GET /api/students/` - List all students (Staff/Admin)
- `GET /api/students/me/` - Get my profile
- `GET /api/students/status/` - Check admission status

### Admission
- `POST /api/admission/submit/` - Submit admission form
- `GET /api/admission/check-validity/` - Check if student is valid

### Hostel
- `POST /api/hostel-applications/` - Apply for hostel (if eligible)
- `GET /api/hostel-applications/` - Get applications

### Payment
- `POST /api/payment/initiate/` - Start payment
- `POST /api/payment/verify/` - Verify payment
- `GET /api/payment/history/` - Payment history

## 💳 Payment Integration

### Razorpay Setup
1. Create account at https://razorpay.com/
2. Get API keys from dashboard
3. Add to `.env`:
   ```env
   RAZORPAY_KEY_ID=rzp_test_xxxxx
   RAZORPAY_KEY_SECRET=your_secret_key
   ```

### Payment Flow
```
Initiate Payment → Razorpay Checkout → Verify Signature → Update Records
```

### Test Cards
- **Success**: 4111 1111 1111 1111
- **Failure**: 4111 1111 1111 1234
- CVV: Any 3 digits, Expiry: Any future date

## 📧 Email Configuration

### Gmail Setup
1. Enable 2-Factor Authentication
2. Generate App Password
3. Add to `.env`:
   ```env
   EMAIL_HOST_USER=your_email@gmail.com
   EMAIL_HOST_PASSWORD=your_app_password
   ```

### Email Notifications
- ✉️ Admission form submitted
- ✉️ Hostel application submitted
- ✉️ Payment successful

## 🗄️ Database Models

### Student
- Personal info (name, DOB, address)
- Academic info (10th/12th %, course)
- Admission workflow (exam, interview, counseling)
- Hostel info (status, preferences, allotment)
- Payment info (total fee, amount paid)

### Transaction
- Razorpay order/payment IDs
- Amount, currency, status
- Linked to student

### HostelApplication
- Hostel preferences (1, 2, 3)
- Emergency contact details
- Application status

### Staff
- Personal and professional info
- Department, designation
- Auto-generated employee ID

## 🧪 Testing

### Using Swagger UI
1. Go to http://127.0.0.1:8000/swagger/
2. Click "Authorize"
3. Enter: `Bearer YOUR_TOKEN`
4. Test all endpoints interactively

### Using cURL
```bash
# Register
curl -X POST http://127.0.0.1:8000/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","username":"student1","password":"Pass123","user_role":"student"}'

# Login
curl -X POST http://127.0.0.1:8000/api/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"Pass123"}'
```

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for complete examples.

## 🎨 Frontend Integration

Example HTML file provided: `payment_example.html`

```javascript
// Get JWT token
const token = localStorage.getItem('token');

// Make API call
fetch('http://127.0.0.1:8000/api/students/me/', {
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
});
```

## 🔒 User Roles

| Role | Permissions |
|------|-------------|
| **Student** | Submit forms, apply hostel, pay fees |
| **Staff** | View all students, manage applications |
| **Admin** | Full access to all features |

## 📦 Tech Stack

- **Backend**: Django 5.2.6, Django REST Framework
- **Database**: PostgreSQL
- **Authentication**: JWT (Simple JWT)
- **Payment**: Razorpay
- **API Docs**: drf-yasg (Swagger/ReDoc)
- **Email**: Django Email with Gmail SMTP

## 🛠️ Project Structure

```
SIH_ERP/
├── SIH_ERP/              # Project settings
├── users/                # User authentication
├── students/             # Student management
│   ├── models.py         # Student, Transaction, HostelApplication
│   ├── views.py          # API endpoints
│   ├── serializers.py    # DRF serializers
│   └── urls.py
├── staff/                # Staff management
├── requirements.txt      # Dependencies
├── .env.example          # Environment template
└── Documentation files
```

## ⚠️ Important Notes

### For Development
- Use test Razorpay keys
- Email notifications work with Gmail
- CORS enabled for all origins

### For Production
- Change `SECRET_KEY`
- Set `DEBUG = False`
- Update `ALLOWED_HOSTS`
- Use production Razorpay keys
- Configure CORS properly
- Enable HTTPS

## 🐛 Troubleshooting

### "Student profile not found"
→ Submit admission form first

### "Not qualified for hostel"
→ Admin must mark all 3 steps (exam, interview, counseling) as passed

### "Payment verification failed"
→ Check Razorpay keys in .env

### "Email not sending"
→ Verify Gmail app password and 2FA enabled

## 📈 Future Enhancements

- [ ] Document upload (certificates, photos)
- [ ] SMS notifications
- [ ] Bulk student import
- [ ] Report generation (PDF)
- [ ] Dashboard with analytics
- [ ] Attendance tracking
- [ ] Library integration

## 👥 Contributing

This project is for Smart India Hackathon 2025.

## 📄 License

[Add your license here]

## 📞 Support

For issues or questions:
- Check documentation files
- Review Swagger docs at `/swagger/`
- Check logs in `logs/` directory

## 🎉 Acknowledgments

Built for Smart India Hackathon 2025 - Student Management System

---

**Made with ❤️ for SIH 2025**
