from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse


class CommunityProjectTests(TestCase):
    def test_digitalis_is_removed_from_community_projects(self):
        response = self.client.get(reverse("portfolio:people"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Digitalis 1.0")

        detail_response = self.client.get(
            reverse("community_project_detail", args=["digitalis-1-0"])
        )
        self.assertEqual(detail_response.status_code, 404)


class RetiredStylesPublicationTests(TestCase):
    def test_styles_publication_route_is_removed(self):
        for path in ("/work/styles/", "/work/styles/brand-guidelines.pdf"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)

    @override_settings(DEBUG=False)
    def test_industry_routes_are_removed_and_show_branded_404(self):
        for path in (
            "/work/industry",
            "/work/industry/",
            "/work/industry/brand-guidelines.pdf",
            "/work/industry/brand-guidelines.pdf/",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertTemplateUsed(response, "404.html")
                self.assertContains(response, 'href="/"', status_code=404)
        for name in ("portfolio:industry", "portfolio:industry_brand_guidelines_pdf"):
            with self.subTest(name=name), self.assertRaises(NoReverseMatch):
                reverse(name)

    def test_retired_assets_are_removed_without_removing_cv(self):
        for asset in ("docs/brand-guidelines.pdf", "css/brand-guidelines.css", "js/brand-guidelines.js"):
            with self.subTest(asset=asset):
                self.assertIsNone(finders.find(asset))
        self.assertIsNotNone(finders.find("kimpiffycv.pdf"))
