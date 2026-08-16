import unittest
import random
from app import app, init_db

class TestPortal(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        init_db()

    def test_public_pages(self):
        # Home
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Announcements', res.data)
        self.assertIn(b'Featured Curriculum Courses', res.data)

        # Courses
        res = self.client.get('/courses')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Data Structures', res.data)
        self.assertIn(b'All Categories', res.data)

        # Course Details
        res = self.client.get('/course/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Course Syllabus', res.data)

        # Contact GET & POST
        res = self.client.get('/contact')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Frequently Asked Questions', res.data)
        
        res = self.client.post('/contact', data={
            'name': 'Test User',
            'email': 'test@example.com',
            'subject': 'Inquiry',
            'message': 'Testing message'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Thank you! Your message has been sent', res.data)

    def test_auth_and_registration(self):
        # Register new student with random credentials
        rand_email = f"student_{random.randint(10000,99999)}@demo.com"
        rand_roll = f"24AIDS{random.randint(100,999)}"
        res = self.client.post('/register', data={
            'name': 'New Student User',
            'email': rand_email,
            'password': 'student123',
            'role': 'student',
            'roll_no': rand_roll,
            'department': 'AI & Data Science',
            'year': '1st Year'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'STUDENT DASHBOARD', res.data)

        # Student Dashboard
        res = self.client.get('/student')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'STUDENT DASHBOARD', res.data)
        self.assertIn(b'studentPerfChart', res.data)

    def test_academic_flow_lms(self):
        # Login as student
        self.client.post('/login', data={'email': 'student@demo.com', 'password': 'student123'})
        
        # Take Online Exam
        res = self.client.get('/exam/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Time Remaining', res.data)

        # Submit Exam
        res = self.client.post('/exam/1', data={
            'q_1': 'B',
            'q_2': 'B',
            'q_3': 'C',
            'q_4': 'B'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Exam completed!', res.data)

        # Submit Assignment
        res = self.client.post('/assignments/1/submit', data={
            'submission_text': 'This is a complete and structured solution for the AVL tree balancing implementation with left and right rotation methods.'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Assignment submitted', res.data)

    def test_teacher_and_admin(self):
        # Teacher Dashboard
        self.client.post('/login', data={'email': 'teacher@demo.com', 'password': 'teacher123'})
        res = self.client.get('/teacher')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Class Intelligence', res.data)
        self.assertIn(b'teacherClassChart', res.data)

        # Create Assignment
        res = self.client.post('/assignments/create', data={
            'course_id': '1',
            'title': f'Test Assignment {random.randint(100,999)}',
            'description': 'Description here',
            'due_date': 'Dec 1, 2026',
            'max_marks': '100'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'published successfully', res.data)

        # Admin Dashboard
        self.client.post('/login', data={'email': 'admin@demo.com', 'password': 'admin123'})
        res = self.client.get('/admin')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Manage Registered Students', res.data)
        self.assertIn(b'Manage Faculty', res.data)
        self.assertIn(b'Manage Courses', res.data)

if __name__ == '__main__':
    unittest.main()
