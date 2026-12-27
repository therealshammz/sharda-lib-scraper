import unittest
from unittest.mock import patch

from sharda_papers import main


class UnifiedCliTests(unittest.TestCase):
    def test_fetch_subcommand_forwards_options_to_fetch_workflow(self):
        args = ["fetch", "--url", "https://library.example.edu/item/1", "--apply"]
        with patch("sharda_papers.scraper.main") as fetch:
            main(args)

        fetch.assert_called_once_with(args[1:])


if __name__ == "__main__":
    unittest.main()
