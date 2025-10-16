"""
Management command to populate the knowledge base with initial data
"""
from django.core.management.base import BaseCommand
from chatbot.models import KnowledgeBase

class Command(BaseCommand):
    help = 'Populate the knowledge base with initial ERP-related Q&A data'

    def handle(self, *args, **options):
        self.stdout.write('Populating knowledge base...')
        
        knowledge_data = [
            # Application Forms
            {
                'category': 'application',
                'question': 'How do I submit an application form?',
                'answer': '''To submit an application form in the ERP system:
1. Log in to your account
2. Navigate to the 'Applications' section from the main menu
3. Click on 'New Application'
4. Select the type of application you want to submit
5. Fill in all required fields marked with an asterisk (*)
6. Upload necessary documents (ensure they are in PDF or JPG format)
7. Review all information carefully
8. Click 'Submit' button
9. You will receive a confirmation email with your application ID

You can track your application status anytime in the 'My Applications' section.''',
                'keywords': ['application', 'submit', 'form', 'apply', 'how to apply'],
                'priority': 10
            },
            {
                'category': 'application',
                'question': 'What documents are required for application submission?',
                'answer': '''Required documents for application submission:
1. Recent passport-size photograph (JPG/PNG, max 200KB)
2. Identity proof (Aadhar Card/PAN Card/Passport)
3. Academic certificates (10th, 12th, and previous degree if applicable)
4. Category certificate (if applicable - SC/ST/OBC)
5. Income certificate (for fee concession)
6. Migration certificate (for students from other universities)
7. Transfer certificate from previous institution

All documents should be scanned clearly and uploaded in PDF or JPG format. Maximum file size: 2MB per document.''',
                'keywords': ['documents', 'required', 'upload', 'certificates', 'application documents'],
                'priority': 9
            },
            {
                'category': 'application',
                'question': 'How can I track my application status?',
                'answer': '''To track your application status:
1. Log in to the ERP system
2. Go to 'My Applications' section
3. You will see a list of all your submitted applications
4. Click on the application ID to view detailed status
5. Status indicators:
   - Pending: Application received, under review
   - In Progress: Being processed by the department
   - Approved: Application accepted
   - Rejected: Application not accepted (reason will be mentioned)
   - Completed: Process finished

You will also receive email notifications for any status changes.''',
                'keywords': ['track', 'status', 'application status', 'check application', 'application tracking'],
                'priority': 8
            },
            
            # Hostel Allocation
            {
                'category': 'hostel',
                'question': 'How does hostel allocation work?',
                'answer': '''Hostel allocation process:

**Step 1: Application**
- Submit hostel application during the specified period (usually at the start of semester)
- Fill in preferences for hostel type and room sharing

**Step 2: Eligibility**
- Students are allocated based on merit, distance from home, and availability
- Priority given to first-year students and those from distant locations

**Step 3: Allocation**
- Allocation results are published on the ERP portal
- You will receive an email notification

**Step 4: Acceptance**
- Accept the allocation within 7 days
- Pay the hostel fees online
- Download the allotment letter

**Step 5: Check-in**
- Report to the hostel office with the allotment letter
- Complete the check-in formalities
- Collect your room keys

Important: Failure to accept allocation within the deadline will result in cancellation.''',
                'keywords': ['hostel', 'allocation', 'room', 'accommodation', 'hostel process', 'dormitory'],
                'priority': 10
            },
            {
                'category': 'hostel',
                'question': 'What are the hostel fees and payment methods?',
                'answer': '''Hostel Fees Structure:
- Single occupancy: ₹40,000 per semester
- Double occupancy: ₹25,000 per semester
- Triple occupancy: ₹18,000 per semester

Fees include:
- Room rent
- Electricity charges
- Water charges
- Basic maintenance
- Security services

Additional charges:
- Mess fees: ₹15,000 per semester (separate)
- Caution deposit: ₹5,000 (one-time, refundable)

Payment Methods:
1. Online payment via ERP portal (Credit/Debit Card, Net Banking, UPI)
2. Bank deposit (download challan from ERP)
3. Demand Draft in favor of the institution

Payment deadline: Within 7 days of allocation acceptance.''',
                'keywords': ['hostel fees', 'payment', 'hostel charges', 'room rent', 'hostel payment'],
                'priority': 9
            },
            {
                'category': 'hostel',
                'question': 'Can I change my hostel room after allocation?',
                'answer': '''Room change policy:

**When room changes are allowed:**
- After one month of initial allocation
- During semester break
- In case of genuine medical reasons (with medical certificate)
- If there are disciplinary issues with roommates

**How to request room change:**
1. Log in to ERP system
2. Go to Hostel section > Room Change Request
3. Fill the request form with valid reason
4. Upload supporting documents if any
5. Submit the request

**Process:**
- Request will be reviewed by hostel warden
- Approval depends on room availability
- You will be notified via email within 7 working days
- If approved, you must complete the room transfer within 3 days

Note: Room changes are subject to availability and approval. Frequent change requests may not be entertained.''',
                'keywords': ['room change', 'hostel change', 'transfer room', 'change accommodation'],
                'priority': 7
            },
            
            # Student Management
            {
                'category': 'student_management',
                'question': 'How do I register as a new student?',
                'answer': '''New Student Registration Process:

**Step 1: Admission Confirmation**
- Receive admission confirmation letter
- Note your temporary registration number

**Step 2: Online Registration**
1. Visit the ERP portal
2. Click on 'New Student Registration'
3. Enter your admission number and date of birth
4. Create a strong password
5. Fill in personal details
6. Upload required documents
7. Submit the form

**Step 3: Verification**
- Your details will be verified by the admission office
- You will receive login credentials via email

**Step 4: Course Registration**
- Log in with your credentials
- Select your courses for the semester
- Confirm your course selection

**Step 5: Fee Payment**
- Pay the semester fees online
- Download the fee receipt

**Step 6: ID Card**
- Visit the ID card office with fee receipt
- Get your student ID card

Complete all steps within 15 days of admission.''',
                'keywords': ['registration', 'new student', 'enroll', 'student registration', 'admission'],
                'priority': 10
            },
            {
                'category': 'student_management',
                'question': 'How can I update my student profile?',
                'answer': '''To update your student profile:

**Personal Information:**
1. Log in to ERP system
2. Go to 'My Profile' section
3. Click 'Edit Profile'
4. Update the following:
   - Contact number
   - Email address
   - Current address
   - Emergency contact details
5. Click 'Save Changes'

**Documents:**
1. Go to 'My Documents' section
2. Click 'Upload New Document'
3. Select document type
4. Upload the file
5. Submit for verification

**Profile Photo:**
1. Go to 'My Profile'
2. Click on profile picture
3. Upload new photo (JPG/PNG, max 200KB)
4. Crop if needed
5. Save

**Important Notes:**
- Some fields like name, date of birth require admin approval
- For such changes, raise a request in 'Profile Change Requests'
- Attach supporting documents (like Aadhar card for name change)
- Changes will be reflected after verification (2-3 working days)''',
                'keywords': ['profile', 'update profile', 'edit profile', 'change details', 'student profile'],
                'priority': 8
            },
            {
                'category': 'student_management',
                'question': 'How do I view my academic records and grades?',
                'answer': '''Viewing Academic Records:

**Current Semester Grades:**
1. Log in to ERP
2. Go to 'Academics' > 'Current Semester'
3. View:
   - Enrolled courses
   - Attendance percentage
   - Assignment scores
   - Mid-term marks
   - Final grades (after semester end)

**Previous Semesters:**
1. Go to 'Academics' > 'Grade History'
2. Select semester from dropdown
3. View detailed grade report
4. Download grade sheet (PDF)

**Overall Performance:**
1. Go to 'Academics' > 'Performance Summary'
2. View:
   - CGPA (Cumulative Grade Point Average)
   - SGPA for each semester
   - Credit summary
   - Rank in class (if available)

**Transcripts:**
1. Go to 'Documents' > 'Request Transcript'
2. Select type (official/unofficial)
3. Pay fees if applicable
4. Download or request physical copy

**Grade Disputes:**
If you find any discrepancy:
1. Go to 'Academics' > 'Grade Dispute'
2. Fill the form with details
3. Submit within 15 days of grade publication''',
                'keywords': ['grades', 'marks', 'academic records', 'transcript', 'CGPA', 'results'],
                'priority': 9
            },
            
            # Staff Management
            {
                'category': 'staff_management',
                'question': 'How do staff members manage student records?',
                'answer': '''Staff Portal - Student Record Management:

**Accessing Student Records:**
1. Log in to staff portal
2. Go to 'Student Management' section
3. Search students by:
   - Roll number
   - Name
   - Department
   - Batch

**Updating Attendance:**
1. Go to 'Attendance' section
2. Select course and date
3. Mark attendance (Present/Absent/Leave)
4. Add remarks if needed
5. Submit attendance

**Grade Entry:**
1. Go to 'Grades' section
2. Select course and assessment type
3. Enter marks for each student
4. Verify entries
5. Submit for approval

**Viewing Student Details:**
- Personal information
- Academic history
- Attendance records
- Fee payment status
- Disciplinary records

**Generating Reports:**
1. Go to 'Reports' section
2. Select report type:
   - Attendance summary
   - Grade distribution
   - Student performance
   - Defaulter list
3. Set filters (date range, department, etc.)
4. Generate and download report

**Communication:**
- Send announcements to students
- Schedule meetings
- Share study materials''',
                'keywords': ['staff', 'teacher', 'faculty', 'manage students', 'staff portal', 'instructor'],
                'priority': 8
            },
            {
                'category': 'staff_management',
                'question': 'How do staff members update their profile and view schedules?',
                'answer': '''Staff Profile and Schedule Management:

**Update Profile:**
1. Log in to staff portal
2. Go to 'My Profile'
3. Update:
   - Contact information
   - Qualification details
   - Research interests
   - Office hours
   - Profile photo
4. Save changes

**View Schedule:**
1. Go to 'My Schedule' section
2. View:
   - Class timetable
   - Exam invigilation duties
   - Meeting schedules
   - Office hours
3. Export to calendar (Google/Outlook)

**Course Management:**
1. Go to 'My Courses'
2. View assigned courses
3. Access:
   - Student list
   - Course materials
   - Assignment submissions
   - Grade book

**Leave Management:**
1. Go to 'Leave' section
2. Apply for leave
3. Select leave type and dates
4. Add reason
5. Submit for approval
6. Track leave status

**Resources:**
- Download forms and templates
- Access institutional policies
- View salary slips
- Submit reimbursement claims''',
                'keywords': ['staff profile', 'schedule', 'timetable', 'faculty schedule', 'teacher profile'],
                'priority': 7
            },
            
            # Fees and Payments
            {
                'category': 'fees',
                'question': 'How do I pay my fees online?',
                'answer': '''Online Fee Payment Process:

**Step 1: View Fee Details**
1. Log in to ERP system
2. Go to 'Fees' section
3. View fee structure:
   - Tuition fees
   - Examination fees
   - Library fees
   - Other charges
4. Check pending amount

**Step 2: Initiate Payment**
1. Click 'Pay Now'
2. Select payment components
3. Review total amount
4. Click 'Proceed to Payment'

**Step 3: Choose Payment Method**
Available options:
- Credit/Debit Card
- Net Banking
- UPI (Google Pay, PhonePe, Paytm)
- Wallets

**Step 4: Complete Payment**
1. Enter payment details
2. Complete authentication (OTP/PIN)
3. Confirm payment

**Step 5: Download Receipt**
1. Payment success page will appear
2. Download receipt immediately
3. Receipt also sent to registered email
4. View in 'Payment History' section

**Important:**
- Payment gateway charges may apply
- Keep transaction ID for reference
- Contact finance office if payment fails but amount deducted
- Late payment may incur penalty charges

**Installment Options:**
Some fee categories allow installment payments. Check with finance office.''',
                'keywords': ['fees', 'payment', 'pay fees', 'online payment', 'fee payment'],
                'priority': 10
            },
            {
                'category': 'fees',
                'question': 'How can I view my payment history and download receipts?',
                'answer': '''Viewing Payment History and Receipts:

**Access Payment History:**
1. Log in to ERP
2. Go to 'Fees' > 'Payment History'
3. View all transactions:
   - Date of payment
   - Amount paid
   - Payment method
   - Transaction ID
   - Status (Success/Failed/Pending)

**Download Receipts:**
1. In payment history, click on transaction
2. Click 'Download Receipt' button
3. Receipt will be downloaded as PDF
4. Receipt contains:
   - Student details
   - Payment date and time
   - Amount paid
   - Transaction reference
   - Official stamp

**Bulk Download:**
1. Select multiple transactions
2. Click 'Download All'
3. All receipts will be downloaded as a ZIP file

**Email Receipts:**
1. Select transaction
2. Click 'Email Receipt'
3. Enter email address
4. Receipt will be sent

**Fee Summary:**
1. Go to 'Fees' > 'Fee Summary'
2. View:
   - Total fees for semester/year
   - Amount paid
   - Pending amount
   - Due date
3. Download summary report

**For Old Receipts:**
If you can't find old receipts online, contact the finance office with your student ID.''',
                'keywords': ['receipt', 'payment history', 'download receipt', 'transaction history', 'fee receipt'],
                'priority': 8
            },
            {
                'category': 'fees',
                'question': 'What should I do if my payment failed but amount was deducted?',
                'answer': '''Payment Failed but Amount Deducted - Resolution Process:

**Immediate Steps:**
1. Don't panic - this is a common issue
2. Don't retry payment immediately
3. Note down the transaction ID
4. Take screenshot of bank statement showing deduction
5. Wait for 24-48 hours for auto-refund

**Check Status:**
1. Log in to ERP
2. Go to 'Fees' > 'Payment History'
3. Check if payment status updated
4. Sometimes there's a delay in status update

**If Not Resolved Automatically:**

**Online Complaint:**
1. Go to 'Fees' > 'Payment Issues'
2. Click 'Report Payment Problem'
3. Fill the form:
   - Transaction ID
   - Date and time
   - Amount deducted
   - Bank name
4. Upload screenshot of bank statement
5. Submit complaint

**Contact Finance Office:**
- Email: finance@institution.edu
- Phone: [Contact Number]
- Provide:
  - Student ID
  - Transaction details
  - Bank statement

**Resolution Time:**
- Issue will be investigated within 3 working days
- Refund processed within 7-10 working days
- Or amount will be adjusted in your fee account

**Prevention:**
- Ensure stable internet connection
- Don't close browser during payment
- Don't press back button
- Wait for confirmation page

**Important:** Keep all transaction records until issue is resolved.''',
                'keywords': ['payment failed', 'amount deducted', 'refund', 'payment issue', 'transaction failed'],
                'priority': 9
            },
            
            # General Information
            {
                'category': 'general',
                'question': 'How do I navigate the ERP system?',
                'answer': '''ERP System Navigation Guide:

**Main Dashboard:**
After login, you'll see the dashboard with:
- Quick links to frequently used sections
- Notifications and announcements
- Pending tasks
- Recent activities

**Main Menu:**
Located on the left sidebar:
- Home
- My Profile
- Academics (for students) / Teaching (for staff)
- Fees
- Hostel
- Applications
- Library
- Documents
- Support

**Top Navigation Bar:**
- Search box (search anything in ERP)
- Notifications bell icon
- Messages icon
- Profile dropdown (settings, logout)

**Quick Actions:**
Most pages have quick action buttons:
- Add/Create
- Edit
- Download
- Print
- Share

**Search Functionality:**
1. Click search box in top bar
2. Type what you're looking for
3. Results show relevant pages and records

**Help Section:**
- Click '?' icon on any page
- View page-specific help
- Access user manual
- Watch tutorial videos

**Mobile Access:**
- ERP is mobile-responsive
- Access from any device
- Download mobile app (if available)

**Tips:**
- Bookmark frequently used pages
- Use keyboard shortcuts (Ctrl+S to save, etc.)
- Enable notifications for important updates''',
                'keywords': ['navigation', 'how to use', 'ERP guide', 'system help', 'user guide'],
                'priority': 7
            },
            {
                'category': 'general',
                'question': 'What should I do if I forgot my password?',
                'answer': '''Password Reset Process:

**Self-Service Password Reset:**
1. Go to ERP login page
2. Click 'Forgot Password?' link
3. Enter your registered email or username
4. Click 'Submit'
5. Check your email for reset link
6. Click the link (valid for 24 hours)
7. Enter new password (must meet requirements)
8. Confirm new password
9. Click 'Reset Password'
10. Log in with new password

**Password Requirements:**
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character (@, #, $, etc.)

**If Email Not Received:**
1. Check spam/junk folder
2. Verify email address is correct
3. Wait 10-15 minutes
4. Try resending reset link

**If Reset Link Expired:**
- Request a new reset link
- Complete the process within 24 hours

**Alternative Method - Contact Support:**
If self-service doesn't work:
1. Contact IT helpdesk
2. Provide:
   - Student/Staff ID
   - Registered email
   - Phone number
3. Verify your identity
4. Password will be reset by admin

**Security Tips:**
- Don't share your password
- Change password regularly
- Use unique password for ERP
- Enable two-factor authentication if available
- Log out after use on shared computers''',
                'keywords': ['password', 'forgot password', 'reset password', 'login issue', 'password recovery'],
                'priority': 9
            },
            {
                'category': 'general',
                'question': 'How do I contact support for technical issues?',
                'answer': '''Technical Support Contact Information:

**Online Support:**
1. Log in to ERP (if possible)
2. Go to 'Help & Support' section
3. Click 'Raise Ticket'
4. Select issue category:
   - Login issues
   - Payment problems
   - Data errors
   - System bugs
   - Feature requests
5. Describe the issue in detail
6. Attach screenshots if relevant
7. Submit ticket
8. You'll receive ticket number

**Email Support:**
- General queries: support@institution.edu
- Technical issues: it-helpdesk@institution.edu
- Fee-related: finance@institution.edu
- Academic queries: academics@institution.edu

**Phone Support:**
- Helpdesk: [Phone Number]
- Available: Monday-Friday, 9 AM - 6 PM
- Saturday: 9 AM - 1 PM

**Live Chat:**
- Available on ERP homepage
- Click chat icon in bottom right
- Connect with support agent
- Available during business hours

**Walk-in Support:**
- IT Help Desk, [Location]
- Timing: Monday-Friday, 10 AM - 5 PM
- Bring your ID card

**Response Time:**
- Critical issues: Within 2 hours
- High priority: Within 24 hours
- Normal issues: Within 48 hours
- Low priority: Within 5 working days

**Before Contacting:**
- Note down error messages
- Take screenshots
- Try clearing browser cache
- Check if issue persists in different browser
- Check internet connection

**Emergency Contact:**
For urgent issues outside business hours:
- Emergency hotline: [Number]
- Available 24/7 for critical issues only''',
                'keywords': ['support', 'help', 'contact', 'technical issue', 'helpdesk', 'problem'],
                'priority': 8
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for data in knowledge_data:
            kb_entry, created = KnowledgeBase.objects.update_or_create(
                question=data['question'],
                defaults={
                    'category': data['category'],
                    'answer': data['answer'],
                    'keywords': data['keywords'],
                    'priority': data['priority'],
                    'is_active': True
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'Created: {data["question"][:50]}...'))
            else:
                updated_count += 1
                self.stdout.write(self.style.WARNING(f'Updated: {data["question"][:50]}...'))
        
        self.stdout.write(self.style.SUCCESS(
            f'\nKnowledge base population completed!'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'Created: {created_count} entries'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'Updated: {updated_count} entries'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'Total: {created_count + updated_count} entries'
        ))
