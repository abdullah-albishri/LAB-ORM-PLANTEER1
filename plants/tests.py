from django.test import TestCase
from django.urls import reverse

from main.models import Contact

from .models import Comment, Country, Plant


class PlanteerTests(TestCase):
    fixtures = ["countries", "plants"]

    def test_pages_load(self):
        urls = [
            reverse("main:home_view"),
            reverse("plants:all_plants_view"),
            reverse("plants:plant_detail_view", args=[1]),
            reverse("plants:add_plant_view"),
            reverse("plants:update_plant_view", args=[1]),
            reverse("plants:search_plants_view") + "?search=palm",
            reverse("plants:country_plants_view", args=[1]),
            reverse("main:contact_view"),
            reverse("main:contact_messages_view"),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_filter_category_and_edible(self):
        res = self.client.get(reverse("plants:all_plants_view"), {"category": "succulent", "is_edible": "yes"})
        self.assertEqual([p.name for p in res.context["plants"]], ["Prickly Pear"])

    def test_related_plants_same_category(self):
        res = self.client.get(reverse("plants:plant_detail_view", args=[1]))
        related = list(res.context["related_plants"])
        self.assertTrue(related)
        self.assertTrue(all(p.category == "tree" and p.pk != 1 for p in related))

    def test_add_comment(self):
        self.client.post(reverse("plants:plant_detail_view", args=[2]), {"full_name": "Ali", "content": "Nice"})
        self.assertTrue(Comment.objects.filter(plant_id=2, full_name="Ali").exists())

    def test_search(self):
        res = self.client.get(reverse("plants:search_plants_view"), {"search": "mint"})
        self.assertIn("Mint", [p.name for p in res.context["plants"]])

    def test_update_and_delete(self):
        self.client.post(reverse("plants:update_plant_view", args=[3]), {
            "name": "Neem Tree", "about": "a", "used_for": "b", "countries": [1, 2], "category": "tree",
        })
        self.assertEqual(Plant.objects.get(pk=3).name, "Neem Tree")
        self.assertEqual(sorted(Plant.objects.get(pk=3).countries.values_list("id", flat=True)), [1, 2])
        self.client.post(reverse("plants:delete_plant_view", args=[3]))
        self.assertFalse(Plant.objects.filter(pk=3).exists())

    def test_filter_by_country(self):
        saudi = Country.objects.get(name="Saudi Arabia")
        res = self.client.get(reverse("plants:all_plants_view"), {"country": saudi.id})
        self.assertEqual(sorted(p.name for p in res.context["plants"]), ["Aloe Vera", "Date Palm"])

    def test_country_page(self):
        mexico = Country.objects.get(name="Mexico")
        res = self.client.get(reverse("plants:country_plants_view", args=[mexico.id]))
        self.assertEqual(sorted(p.name for p in res.context["plants"]), ["Echeveria", "Prickly Pear", "Sunflower"])
        self.assertEqual(self.client.get(reverse("plants:country_plants_view", args=[999])).status_code, 404)

    def test_detail_links_to_countries(self):
        res = self.client.get(reverse("plants:plant_detail_view", args=[1]))
        self.assertContains(res, reverse("plants:country_plants_view", args=[Country.objects.get(name="Iraq").id]))

    def test_contact(self):
        self.client.post(reverse("main:contact_view"), {
            "first_name": "Ahmed", "last_name": "Mohammed", "email": "a@example.com", "message": "Hi",
        })
        self.assertEqual(Contact.objects.count(), 1)
