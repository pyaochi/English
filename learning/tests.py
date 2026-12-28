from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone

from .catalog import PAGES, SKILLS
from .models import Answer, Lesson, LessonProgress
from .progress import complete


class FoundationTests(TestCase):
    credentials = {"username": "reader", "password": "Sample-only-River89!"}

    def finish(self, key):
        answer = Answer.objects.get(question__exercise__lesson__key=key,
                                    question__exercise__title="Quick check",
                                    question__position=1, correct=True)
        return self.client.post(f"/study/{key}/", {"answer": answer.pk})

    def register(self):
        password = self.credentials["password"]
        return self.client.post("/register/", {
            "username": "reader", "password1": password, "password2": password,
        })

    def test_navigation_and_activities(self):
        for key, name in PAGES.items():
            path = "/" if key == "dashboard" else f"/{key}/"
            self.assertContains(self.client.get(path), f"<b>{name}</b>")
        for skill in SKILLS:
            self.assertContains(self.client.get(f"/study/{skill.key}/"), Lesson.objects.get(key=skill.key).task)
            self.finish(skill.key)

    def test_guest_conversion_and_return(self):
        for _ in range(2):
            self.finish("grammar")
        self.assertEqual(self.client.get("/").context["xp"], 10)
        self.assertRedirects(self.register(), "/")
        self.finish("grammar")
        self.finish("vocabulary")
        self.assertEqual(LessonProgress.objects.count(), 2)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/").context["count"], 0)
        self.assertRedirects(self.client.post("/login/", self.credentials), "/")
        page = self.client.get("/")
        self.assertEqual(page.context["count"], 2)
        self.assertEqual(page.context["upcoming"], "reading")

    def test_isolation(self):
        self.register()
        self.finish("grammar")
        other = Client()
        other.force_login(get_user_model().objects.create_user(username="other"))
        self.assertEqual(other.get("/").context["count"], 0)
        self.client.post("/logout/")
        self.finish("grammar")
        self.finish("vocabulary")
        self.client.post("/login/", self.credentials)
        self.assertEqual(set(self.client.get("/").context["done"]), {"grammar"})

    def test_auth_errors(self):
        response = self.client.post("/register/", {
            "username": "reader", "password1": "123", "password2": "123",
        })
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(get_user_model().objects.exists())
        response = self.client.post("/login/", self.credentials)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_invalid_routes_and_methods(self):
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertEqual(self.client.get("/missing/").status_code, 404)
        self.assertEqual(self.client.post("/study/missing/").status_code, 404)
        self.assertEqual(self.client.put("/study/grammar/").status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post("/study/grammar/").status_code, 403)
        self.assertEqual(self.client.get("/").context["xp"], 0)

    def test_completion_and_review(self):
        for skill in SKILLS:
            self.finish(skill.key)
        page = self.client.get("/")
        self.assertContains(page, "Start checkpoint")
        self.assertContains(self.client.get("/study/grammar/"), "Finish review")
        self.assertEqual(page.context["percent"], 100)
        self.assertEqual(page.context["streak"], 1)

    def test_streak_ends_at_gap(self):
        user = get_user_model().objects.create_user(username="example")
        self.client.force_login(user)
        for skill, days in zip(SKILLS, [1, 2, 4]):
            complete(user, Lesson.objects.get(key=skill.key), timezone.now() - timedelta(days=days))
        self.assertEqual(self.client.get("/").context["streak"], 2)
