import unittest
from pathlib import Path

class TestErrorHandlingSkill(unittest.TestCase):
    def test_skill_markdown_exists(self):
        skill_path = Path("skills/error-handling/SKILL.md")
        self.assertTrue(skill_path.is_file(), "skills/error-handling/SKILL.md must exist")
        content = skill_path.read_text(encoding="utf-8")
        self.assertIn("Fail Loud", content)
        self.assertIn("When to Use", content)
        self.assertIn("Worked Example", content)

if __name__ == "__main__":
    unittest.main()
