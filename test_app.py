import unittest
from streamlit.testing.v1 import AppTest


class TestApp(unittest.TestCase):
    def test_navigation_and_language(self):
        app=AppTest.from_file("app.py",default_timeout=30).run()
        self.assertFalse(app.exception)
        app.sidebar.radio(key="page").set_value("analysis").run()
        app.number_input(key="P").set_value(150.0).run()
        app.sidebar.radio(key="lang").set_value("English").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.sidebar.radio(key="page").value,"analysis")
        self.assertEqual(app.number_input(key="P").value,150)
        app.sidebar.radio(key="theme").set_value("dark").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.number_input(key="P").value,150)
        app.sidebar.radio(key="page").set_value("theory").run()
        self.assertFalse(app.exception)
        app.sidebar.radio(key="page").set_value("analysis").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.number_input(key="P").value,150)

    def test_custom_and_moving(self):
        app=AppTest.from_file("app.py",default_timeout=60).run()
        app.sidebar.radio(key="page").set_value("custom").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.metric)
        app.selectbox(key="c_preset").set_value("Warren").run()
        app.button(key="c_load").click().run()
        self.assertFalse(app.exception)
        app.sidebar.radio(key="lang").set_value("English").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.sidebar.radio(key="page").value,"custom")
        app.sidebar.radio(key="page").set_value("moving").run()
        app.button(key="m_run").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric),3)

    def test_study_and_optimization(self):
        app=AppTest.from_file("app.py",default_timeout=60).run()
        app.sidebar.radio(key="page").set_value("study").run()
        app.multiselect(key="s_kinds").set_value(["Pratt"]).run()
        app.multiselect(key="s_h").set_value([5]).run()
        app.button(key="run").click().run()
        self.assertFalse(app.exception)
        app.sidebar.radio(key="page").set_value("opt").run()
        app.button(key="run").click().run()
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
