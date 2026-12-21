from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AuthViewsTests(TestCase):
    def test_home_redirects_to_circuits_list(self):
        response = self.client.get(reverse('home'))
        self.assertRedirects(response, reverse('circuits:list'))

    def test_register_page_renders(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/register.html')

    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'newrider',
                'password1': 'Str0ngPass!23',
                'password2': 'Str0ngPass!23',
            },
        )
        self.assertRedirects(response, reverse('circuits:list'))
        self.assertTrue(User.objects.filter(username='newrider').exists())
        self.assertEqual(
            self.client.session.get('_auth_user_id'),
            str(User.objects.get(username='newrider').pk),
        )

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'badrider',
                'password1': 'Str0ngPass!23',
                'password2': 'Different!23',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='badrider').exists())

    def test_login_and_logout_flow(self):
        User.objects.create_user(username='rider1', password='Password!123')

        login_get = self.client.get(reverse('login'))
        self.assertEqual(login_get.status_code, 200)
        self.assertTemplateUsed(login_get, 'registration/login.html')

        bad_login = self.client.post(
            reverse('login'),
            {'username': 'rider1', 'password': 'wrongpassword'},
        )
        self.assertEqual(bad_login.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        good_login = self.client.post(
            reverse('login'),
            {'username': 'rider1', 'password': 'Password!123'},
        )
        self.assertRedirects(good_login, reverse('circuits:list'))
        self.assertIn('_auth_user_id', self.client.session)

        logout_get = self.client.get(reverse('logout'))
        self.assertEqual(logout_get.status_code, 405)

        logout_post = self.client.post(reverse('logout'))
        self.assertRedirects(logout_post, reverse('circuits:list'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_authenticated_user_redirected_from_login_and_register(self):
        user = User.objects.create_user(username='rider2', password='Password!123')
        self.client.force_login(user)

        self.assertRedirects(self.client.get(reverse('login')), reverse('circuits:list'))
        self.assertRedirects(self.client.get(reverse('register')), reverse('circuits:list'))
