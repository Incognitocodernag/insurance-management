import re

from django.contrib.auth.models import Group, User
from django.test import Client, TestCase
from django.urls import reverse

from insurance.models import Category, Policy, PolicyRecord
from .models import Customer


class CustomerAccessTests(TestCase):
    def setUp(self):
        customer_group, _ = Group.objects.get_or_create(name='CUSTOMER')
        self.customer_user = User.objects.create_user(
            username='demo-customer', password='demo-password'
        )
        self.customer_user.groups.add(customer_group)
        self.customer = Customer.objects.create(
            user=self.customer_user, address='Demo Street', mobile='0000000000'
        )
        self.staff_user = User.objects.create_user(
            username='demo-staff', password='demo-password', is_staff=True
        )

    def test_anonymous_user_cannot_open_customer_dashboard(self):
        response = self.client.get(reverse('customer-dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_customer_dashboard_renders_without_profile_picture(self):
        self.client.force_login(self.customer_user)
        self.client.raise_request_exception = False
        response = self.client.get(reverse('customer-dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_staff_user_cannot_open_customer_dashboard(self):
        self.client.force_login(self.staff_user)
        self.client.raise_request_exception = False
        response = self.client.get(reverse('customer-dashboard'))
        self.assertIn(response.status_code, (302, 403))

    def test_anonymous_user_cannot_browse_customer_policy_application(self):
        self.client.raise_request_exception = False
        response = self.client.get(reverse('apply-policy'))
        self.assertIn(response.status_code, (302, 403))


class CustomerMutationTests(TestCase):
    def setUp(self):
        customer_group, _ = Group.objects.get_or_create(name='CUSTOMER')
        self.customer_user = User.objects.create_user(
            username='demo-customer', password='demo-password'
        )
        self.customer_user.groups.add(customer_group)
        self.customer = Customer.objects.create(
            user=self.customer_user, address='Demo Street', mobile='0000000000'
        )
        category = Category.objects.create(category_name='Demo')
        self.policy = Policy.objects.create(
            category=category,
            policy_name='Demo policy',
            sum_assurance=1000,
            premium=100,
            tenure=1,
        )

    def test_customer_apply_with_get_does_not_create_policy_record(self):
        self.client.force_login(self.customer_user)
        response = self.client.get(reverse('apply', args=(self.policy.pk,)))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(PolicyRecord.objects.count(), 0)

    def test_customer_can_apply_with_post(self):
        self.client.force_login(self.customer_user)
        response = self.client.post(reverse('apply', args=(self.policy.pk,)))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(PolicyRecord.objects.count(), 1)
        record = PolicyRecord.objects.get()
        self.assertEqual(record.status, 'Pending')
        self.assertEqual(record.customer, self.customer)

    def test_apply_post_rejects_missing_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.customer_user)
        response = csrf_client.post(reverse('apply', args=(self.policy.pk,)))
        self.assertEqual(response.status_code, 403)


class CustomerSignupTests(TestCase):
    def test_signup_form_does_not_require_a_profile_picture(self):
        response = self.client.get(reverse('customersignup'))
        self.assertEqual(response.status_code, 200)
        profile_picture_input = re.search(
            r'<input\b[^>]*\bname="profile_pic"[^>]*>',
            response.content.decode(),
        )
        self.assertIsNotNone(profile_picture_input)
        self.assertNotRegex(profile_picture_input.group(0), r'\brequired(?:\s|=|>)')

    def test_invalid_signup_renders_validation_errors(self):
        response = self.client.post(reverse('customersignup'), {
            'first_name': '',
            'last_name': '',
            'username': '',
            'password': '',
            'address': '',
            'mobile': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['userForm'].errors)
        self.assertTrue(response.context['customerForm'].errors)

    def test_valid_signup_creates_customer_and_redirects_to_login(self):
        response = self.client.post(reverse('customersignup'), {
            'first_name': 'Demo',
            'last_name': 'User',
            'username': 'new-demo-user',
            'password': 'local-demo-password',
            'address': 'Demo Street',
            'mobile': '0000000000',
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='new-demo-user')
        self.assertTrue(user.check_password('local-demo-password'))
        self.assertNotEqual(user.password, 'local-demo-password')
        self.assertTrue(user.groups.filter(name='CUSTOMER').exists())
        self.assertTrue(Customer.objects.filter(user=user).exists())

    def test_weak_password_is_rejected_with_validation_error(self):
        response = self.client.post(reverse('customersignup'), {
            'first_name': 'Demo',
            'last_name': 'User',
            'username': 'new-demo-user',
            'password': 'abc123',
            'address': 'Demo Street',
            'mobile': '0000000000',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('password', response.context['userForm'].errors)
        self.assertContains(response, 'Please correct the errors below:')
        self.assertFalse(User.objects.filter(username='new-demo-user').exists())

    def test_invalid_login_renders_error_message(self):
        response = self.client.post(reverse('customerlogin'), {
            'username': 'missing-user',
            'password': 'wrong-password',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct')
