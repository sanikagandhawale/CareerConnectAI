import shutil
import tempfile
from io import BytesIO

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from accounts.models import User
from companies.models import Company

from .models import Student


def image_upload(name="me.png", fmt="PNG"):
    buffer = BytesIO()
    Image.new("RGB", (40, 40), (200, 100, 50)).save(buffer, fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class ProfilePictureTests(TestCase):
    def setUp(self):
        # Write test files to a temporary folder, never to the real private_media
        self.tmp = tempfile.mkdtemp()
        field = Student._meta.get_field("profile_picture")
        original = field.storage
        field.storage = FileSystemStorage(location=self.tmp)

        def restore():
            field.storage = original
            shutil.rmtree(self.tmp, ignore_errors=True)
        self.addCleanup(restore)

        self.u1 = User.objects.create_user("s1@x.com", "s1@x.com", "pass12345", name="One", role="student")
        self.s1 = Student.objects.create(user=self.u1)
        self.u2 = User.objects.create_user("s2@x.com", "s2@x.com", "pass12345", name="Two", role="student")
        self.s2 = Student.objects.create(user=self.u2)
        self.client.login(username="s1@x.com", password="pass12345")

    def upload(self, **kw):
        return self.client.post(reverse("students:picture_upload"), {"picture": image_upload(**kw)}, follow=True)

    def test_valid_upload(self):
        self.upload()
        self.s1.refresh_from_db()
        self.assertTrue(self.s1.profile_picture)
        self.assertTrue(self.s1.profile_picture.name.endswith(".png"))
        self.assertTrue(self.s1.profile_picture.storage.exists(self.s1.profile_picture.name))

    def test_webp_and_jpeg_accepted(self):
        self.upload(name="a.webp", fmt="WEBP")
        self.s1.refresh_from_db()
        self.assertTrue(self.s1.profile_picture.name.endswith(".webp"))
        self.upload(name="b.jpg", fmt="JPEG")
        self.s1.refresh_from_db()
        self.assertTrue(self.s1.profile_picture.name.endswith(".jpg"))

    def test_replace_deletes_old_file(self):
        self.upload()
        self.s1.refresh_from_db()
        old = self.s1.profile_picture.name
        self.upload(name="new.jpg", fmt="JPEG")
        self.s1.refresh_from_db()
        self.assertNotEqual(old, self.s1.profile_picture.name)
        self.assertFalse(self.s1.profile_picture.storage.exists(old))

    def test_fake_image_rejected(self):
        fake = SimpleUploadedFile("evil.png", b"this is not an image", content_type="image/png")
        response = self.client.post(reverse("students:picture_upload"), {"picture": fake}, follow=True)
        self.assertContains(response, "not a valid image")
        self.s1.refresh_from_db()
        self.assertFalse(self.s1.profile_picture)

    def test_wrong_extension_rejected(self):
        response = self.upload(name="anim.gif", fmt="GIF")
        self.assertContains(response, "Only JPG, JPEG, PNG and WEBP")
        self.s1.refresh_from_db()
        self.assertFalse(self.s1.profile_picture)

    def test_oversize_rejected(self):
        big = SimpleUploadedFile("big.png", b"0" * (2 * 1024 * 1024 + 1), content_type="image/png")
        response = self.client.post(reverse("students:picture_upload"), {"picture": big}, follow=True)
        self.assertContains(response, "too large")
        self.s1.refresh_from_db()
        self.assertFalse(self.s1.profile_picture)

    def test_remove_picture(self):
        self.upload()
        self.s1.refresh_from_db()
        name, storage = self.s1.profile_picture.name, self.s1.profile_picture.storage
        self.client.post(reverse("students:picture_remove"))
        self.s1.refresh_from_db()
        self.assertFalse(self.s1.profile_picture)
        self.assertFalse(storage.exists(name))

    def test_owner_can_view_picture(self):
        self.upload()
        self.s1.refresh_from_db()
        response = self.client.get(reverse("students:profile_picture", args=[self.s1.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG"))

    def test_other_student_cannot_view_picture(self):
        self.upload()
        self.s1.refresh_from_db()
        self.client.logout()
        self.client.login(username="s2@x.com", password="pass12345")
        self.assertEqual(self.client.get(reverse("students:profile_picture", args=[self.s1.pk])).status_code, 404)

    def test_anonymous_redirected(self):
        self.upload()
        self.s1.refresh_from_db()
        self.client.logout()
        response = self.client.get(reverse("students:profile_picture", args=[self.s1.pk]))
        self.assertEqual(response.status_code, 302)

    def test_unrelated_company_blocked_and_admin_allowed(self):
        self.upload()
        self.s1.refresh_from_db()
        url = reverse("students:profile_picture", args=[self.s1.pk])
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        Company.objects.create(user=cu)
        self.client.logout()
        self.client.login(username="c@x.com", password="pass12345")
        self.assertEqual(self.client.get(url).status_code, 404)
        User.objects.create_user("a@x.com", "a@x.com", "pass12345", name="Admin", role="admin")
        self.client.logout()
        self.client.login(username="a@x.com", password="pass12345")
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_default_avatar_shown_without_picture(self):
        response = self.client.get(reverse("students:profile"))
        self.assertContains(response, "avatar-default")