from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .mock import DURATION, TIMES, turns
from .mock_scores import convert, evaluate, half, paper, written
from .models import IELTSMock, IELTSAssessment


class SimulatorTests(TestCase):
    def start(self, mode="full", track="academic"):
        self.url = self.client.post(f"/ielts/{track}/mock/{mode}/start/").url
        return IELTSMock.objects.latest("pk")

    def send(self, skill, action, **answers):
        return self.client.post(self.url, dict(answers, stage=skill, action=action))

    def test_lengths_and_scales(self):
        for track in ("general", "academic"):
            for skill in ("reading", "listening"):
                sections = paper(track, skill)
                items = [item for section in sections for item in section["questions"]]
                self.assertEqual(len(items), 40)
                if skill == "reading":
                    self.assertGreaterEqual(sum(len(s["passage"].split()) for s in sections), 2150)
                else:
                    self.assertEqual([len(s["questions"]) for s in sections], [10]*4)
                for item in items:
                    if item["options"]:
                        self.assertIn(item["accepted"][0], item["options"])
                    elif skill == "reading":
                        self.assertTrue(any(item["accepted"][0].lower() in s["passage"].lower() for s in sections), item)
                self.assertEqual(evaluate(track, skill, {})["band"], 0)
        for scale, mark in [("academic", 30), ("general", 35), ("listening", 30)]:
            self.assertEqual(convert(scale, mark), 7)
            self.assertEqual(convert(scale, 40), 9)
            self.assertEqual(convert(scale, 0), 0)
        self.assertEqual(sum(t["duration"] for t in turns()), 780)
        self.assertEqual(len(TIMES), 4)
        self.assertEqual(half(6.25), 6.5)
        self.assertEqual(half(6.75), 7)

    def test_full_routes(self):
        for track in ("academic", "general"):
            run = self.start(track=track)
            for skill, minutes in DURATION.items():
                self.assertContains(self.client.get(self.url), "instructions")
                self.send(skill, "begin")
                run.refresh_from_db()
                self.assertEqual(run.deadline-run.started, timedelta(minutes=minutes))
                page = self.client.get(self.url)
                self.assertContains(page, 'id="sim"')
                if skill in ("reading", "listening"):
                    items = [q for s in paper(track, skill) for q in s["questions"]]
                    data = {str(i): q["accepted"][0] for i,q in enumerate(items,1)}
                    self.assertNotContains(page, items[0]["why"])
                else:
                    data = {"1":"I am working in a new role.", "2":"The company should pay."}
                self.assertTrue(self.send(skill, "save", **data).json()["saved"])
                report = self.send(skill, "finish", **data)
                self.send(skill, "finish")
            run.refresh_from_db()
            self.assertEqual(run.results["listening"]["raw"], 40)
            self.assertEqual(run.results["reading"]["raw"], 40)
            self.assertIsNone(run.overall)
            self.assertContains(self.client.get(report.url), "Speaking ratings required")
            self.client.post(report.url+"speaking/", {"action":"rate","flow":"6","sound":"7"})
            run.refresh_from_db()
            self.assertEqual(run.overall, half(sum(row["band"] for row in run.results.values())/4))
            response = self.client.get(report.url)
            self.assertContains(response, "Task Achievement")
            self.assertContains(response, "Task Response")
            self.assertContains(response, "Pronunciation")
            self.assertContains(response, "Accepted:", count=80)
            self.assertContains(response, "I am working")
            self.assertEqual(Client().get(report.url).status_code, 404)
        self.assertFalse(IELTSAssessment.objects.exists())

    def test_timer_and_ownership(self):
        run = self.start("listening")
        self.send("listening", "begin")
        run.refresh_from_db()
        deadline = run.deadline
        self.send("listening","begin")
        self.send("listening","save", **{"1":"bellamy","55":"bad"})
        run.refresh_from_db()
        self.assertEqual(run.deadline, deadline)
        self.assertEqual(run.answers, {"listening":{"1":"bellamy"}})
        self.assertEqual(Client().get(self.url).status_code, 404)
        self.assertEqual(self.send("listening","save", **{"6":"invented"}).status_code,400)
        with patch("learning.mock.timezone.now", return_value=deadline+timedelta(seconds=3)):
            self.send("listening","finish", **{"1":"wrong"})
        run.refresh_from_db()
        self.assertTrue(run.results["listening"]["expired"])
        self.assertEqual(run.results["listening"]["raw"], 1)
        self.assertEqual(run.overall, 1)

    def test_comparison_and_transfer(self):
        first = self.start("reading")
        self.send("reading","begin")
        self.send("reading","finish")
        self.start("reading")
        self.send("reading","begin")
        result = self.send("reading","finish")
        self.assertContains(self.client.get(result.url+f"?compare={first.token}"), "Previous: 0.0")
        self.assertContains(self.client.get("/ielts/academic/mock/"), "Examination history")
        password = "Mock-User#2035-House"
        self.client.post("/register/", {"username":"writer", "password1":password, "password2":password})
        self.assertEqual(IELTSMock.objects.filter(user__username="writer").count(),2)
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(self.client.get(result.url).status_code,404)
        self.assertEqual(self.client.get("/ielts/general/mock/full/start/").status_code,405)

    @override_settings(WRITING_AI_KEY="testing")
    @patch("learning.mock_ai.tutor_response")
    def test_opt_in_weighting(self, provider):
        self.client.force_login(get_user_model().objects.create_user("student"))
        run = self.start("writing")
        self.send("writing","begin")
        result = self.send("writing","finish", **{"1":"Buses declined.","2":"Employers should contribute."})
        self.assertEqual(self.client.post(result.url+"writing/").status_code,404)
        provider.assert_not_called()
        provider.side_effect = [
            {"scores":dict.fromkeys(written("academic", i, "")["scores"], value), "evidence":"Review examples."}
            for i,value in [(1,3),(2,6)]]
        self.client.post(result.url+"writing/", {"consent":"yes"})
        run.refresh_from_db()
        self.assertEqual(run.overall, 5)
        self.assertContains(self.client.get(result.url), "AI estimate")

    @override_settings(SPEAKING_AI_KEY="testing")
    @patch("learning.mock_ai.urlopen")
    def test_audio_opt_in_and_provider_failure(self, request):
        import json
        from django.core.cache import cache
        user = get_user_model().objects.create_user("speaker")
        self.client.force_login(user)
        run = self.start("speaking")
        self.send("speaking", "begin")
        report = self.send("speaking", "finish", **{"17":"Small companies might face higher costs."})
        run.refresh_from_db()
        self.assertIsNone(run.overall)
        url = report.url+"speaking/"
        self.assertEqual(self.client.post(url, {}).status_code,404)
        request.assert_not_called()
        import io
        import wave
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "PCM"))
            wav.writeframes(bytes(32000))
        def submit(content=buf.getvalue()):
            audio = SimpleUploadedFile("test.wav", content)
            return self.client.post(url, {"consent":"yes","audio":audio})
        submit(buf.getvalue()[:-32])
        request.assert_not_called()
        cache.delete(f"mock-ai:{user.pk}:speaking")
        request.side_effect = OSError
        submit()
        request.assert_called_once()
        run.refresh_from_db()
        self.assertIsNone(run.overall)
        cache.delete(f"mock-ai:{user.pk}:speaking")
        request.side_effect = None
        data = {"scores":{name:7 for name, _, _ in run.results["speaking"]["rows"]},
                "evidence":"Stress supported contrast."}
        request.return_value.__enter__.return_value.read.return_value = json.dumps(
            {"choices":[{"message":{"content":json.dumps(data)}}]})
        submit()
        run.refresh_from_db()
        self.assertEqual(run.overall,7)
        self.assertContains(self.client.get(report.url), "AI audio estimate")
        self.assertNotIn("audio",run.answers["speaking"])
