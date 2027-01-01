import contextlib
import io
import tempfile
import unittest

from billing import contacts
from billing.cli import main
from billing.store import Store


class ContactsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def test_003_ac1_a_contact_is_stored_with_name_and_address(self):
        self.assertEqual(main(["--data", self.folder, "add-contact", "Ada", "ada@example.com"]), 0)
        self.assertEqual(Store(self.folder).contacts, [{"name": "Ada", "email": "ada@example.com"}])

    def test_003_ac2_contacts_are_listed_in_the_order_added(self):
        for name in ("Bo", "Ada"):
            main(["--data", self.folder, "add-contact", name, name.lower() + "@example.com"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--data", self.folder, "list-contacts"])
        self.assertEqual(out.getvalue(), "Bo <bo@example.com>\nAda <ada@example.com>\n")

    def test_003_ac3_the_same_address_again_replaces_the_name(self):
        store = Store(self.folder)
        contacts.add(store, "Ada Byron", "ada@example.com")
        contacts.add(store, "Ada Lovelace", "ada@example.com")
        self.assertEqual(store.contacts, [{"name": "Ada Lovelace", "email": "ada@example.com"}])
