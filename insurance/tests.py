import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from customer.models import Customer
from .models import Category, Policy, PolicyRecord, Question


class AdminAccessTests(TestCase):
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
        self.category = Category.objects.create(category_name='Demo')
        self.policy = Policy.objects.create(
            category=self.category,
            policy_name='Demo policy',
            sum_assurance=1000,
            premium=100,
            tenure=1,
        )
        self.record = PolicyRecord.objects.create(
            customer=self.customer, Policy=self.policy
        )
        self.question = Question.objects.create(
            customer=self.customer, description='Demo question'
        )

    def test_customer_cannot_open_admin_dashboard(self):
        self.client.force_login(self.customer_user)
        response = self.client.get(reverse('admin-dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_customer_cannot_open_admin_data_pages(self):
        self.client.force_login(self.customer_user)
        self.client.raise_request_exception = False
        routes = (
            'admin-view-customer', 'admin-category', 'admin-add-category',
            'admin-view-category', 'admin-update-category', 'admin-policy',
            'admin-add-policy', 'admin-view-policy', 'admin-update-policy',
            'admin-delete-category', 'admin-delete-policy',
            'admin-view-policy-holder', 'admin-view-approved-policy-holder',
            'admin-view-disapproved-policy-holder',
            'admin-view-waiting-policy-holder', 'admin-question',
        )
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertIn(response.status_code, (302, 403))

    def test_customer_cannot_open_admin_edit_pages(self):
        self.client.force_login(self.customer_user)
        routes = (
            ('update-customer', self.customer.pk),
            ('update-category', self.category.pk),
            ('update-policy', self.policy.pk),
            ('update-question', self.question.pk),
        )
        for route, object_id in routes:
            with self.subTest(route=route):
                response = self.client.get(reverse(route, args=(object_id,)))
                self.assertIn(response.status_code, (302, 403))

    def test_staff_can_open_admin_dashboard(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('admin-dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_staff_can_view_customer_without_profile_picture(self):
        self.client.force_login(self.staff_user)
        self.client.raise_request_exception = False
        response = self.client.get(reverse('admin-view-customer'))
        self.assertEqual(response.status_code, 200)


class AdminMutationTests(TestCase):
    def setUp(self):
        self.customer_user = User.objects.create_user(
            username='demo-customer', password='original-demo-password'
        )
        self.customer = Customer.objects.create(
            user=self.customer_user, address='Demo Street', mobile='0000000000'
        )
        self.staff_user = User.objects.create_user(
            username='demo-staff', password='demo-password', is_staff=True
        )
        category = Category.objects.create(category_name='Demo')
        self.policy = Policy.objects.create(
            category=category,
            policy_name='Demo policy',
            sum_assurance=1000,
            premium=100,
            tenure=1,
        )
        self.record = PolicyRecord.objects.create(
            customer=self.customer, Policy=self.policy
        )

    def test_staff_get_approval_rejects_get_and_keeps_pending(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(
            reverse('approve-request', args=(self.record.pk,))
        )
        self.record.refresh_from_db()
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.record.status, 'Pending')

    def test_staff_can_approve_with_post(self):
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse('approve-request', args=(self.record.pk,))
        )
        self.record.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.record.status, 'Approved')

    def test_staff_get_delete_rejects_get_and_keeps_policy(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('delete-policy', args=(self.policy.pk,)))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Policy.objects.filter(pk=self.policy.pk).exists())

    def test_customer_cannot_delete_policy_with_post(self):
        self.client.force_login(self.customer_user)
        response = self.client.post(
            reverse('delete-policy', args=(self.policy.pk,))
        )
        self.assertIn(response.status_code, (302, 403))
        self.assertTrue(Policy.objects.filter(pk=self.policy.pk).exists())

    def test_staff_profile_edit_preserves_password_when_password_is_blank(self):
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse('update-customer', args=(self.customer.pk,)),
            {
                'first_name': 'Updated',
                'last_name': 'Customer',
                'username': self.customer_user.username,
                'new_password': '',
                'address': 'Updated Street',
                'mobile': '1111111111',
            },
        )
        self.customer_user.refresh_from_db()
        self.customer.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.customer_user.check_password('original-demo-password'))
        self.assertEqual(self.customer_user.first_name, 'Updated')
        self.assertEqual(self.customer.address, 'Updated Street')

    def test_staff_can_change_password_with_valid_new_password(self):
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse('update-customer', args=(self.customer.pk,)),
            {
                'first_name': 'Demo',
                'last_name': 'Customer',
                'username': self.customer_user.username,
                'new_password': 'Updated-local-demo-password-123',
                'address': 'Demo Street',
                'mobile': '0000000000',
            },
        )
        self.customer_user.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            self.customer_user.check_password('Updated-local-demo-password-123')
        )
        self.assertFalse(self.customer_user.check_password('original-demo-password'))

    def test_update_question_prefills_and_updates_comment(self):
        question = Question.objects.create(
            customer=self.customer,
            description='Sample question',
            admin_comment='Initial demo reply',
        )
        self.client.force_login(self.staff_user)
        get_resp = self.client.get(reverse('update-question', args=(question.pk,)))
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'Initial demo reply')

        post_resp = self.client.post(
            reverse('update-question', args=(question.pk,)),
            {'description': 'Sample question', 'admin_comment': 'Updated demo reply'},
        )
        self.assertEqual(post_resp.status_code, 302)
        question.refresh_from_db()
        self.assertEqual(question.admin_comment, 'Updated demo reply')

    def test_contactus_succeeds_with_empty_receiving_list(self):
        with self.settings(
            EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
            EMAIL_RECEIVING_USER=[],
        ):
            response = self.client.post('/contactus', {
                'Name': 'Demo Visitor',
                'Email': 'visitor@demo.invalid',
                'Message': 'Testing contact form delivery.',
            })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your message sent successfully')


class PolicyRecordTests(TestCase):
    def test_string_representation_is_text(self):
        user = User.objects.create_user(username='record-customer')
        customer = Customer.objects.create(
            user=user, address='Demo Street', mobile='0000000000'
        )
        category = Category.objects.create(category_name='Demo')
        policy = Policy.objects.create(
            category=category,
            policy_name='Demo policy',
            sum_assurance=1000,
            premium=100,
            tenure=1,
        )
        record = PolicyRecord.objects.create(customer=customer, Policy=policy)
        self.assertEqual(str(record), 'Demo policy')


class TemplateAssetTests(SimpleTestCase):
    def test_templates_do_not_use_insecure_or_malformed_asset_urls(self):
        templates_dir = Path(settings.BASE_DIR) / 'templates'
        insecure_asset_url = re.compile(
            r'''(?:src|href)\s*=\s*["'](?://|http://|https:https://)'''
        )
        for template_path in templates_dir.rglob('*.html'):
            with self.subTest(template=template_path.name):
                template = template_path.read_text(encoding='utf-8')
                self.assertIsNone(insecure_asset_url.search(template))

    def test_templates_do_not_reference_missing_background_or_misordered_bootstrap_js(self):
        templates_dir = Path(settings.BASE_DIR) / 'templates'
        for template_path in templates_dir.rglob('*.html'):
            with self.subTest(template=template_path.name):
                template = template_path.read_text(encoding='utf-8')
                self.assertNotIn('background.png', template)
                bootstrap_pos = template.find('bootstrap.min.js')
                jquery_pos = template.find('jquery')
                if bootstrap_pos != -1 and jquery_pos != -1:
                    self.assertLess(jquery_pos, bootstrap_pos)
