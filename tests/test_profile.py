from pathlib import Path
import datetime as dt
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "scripts"))
import generate_profile as gen

def fixture():
    start=dt.date(2025,1,5)  # Sunday
    weeks=[]
    for w in range(53):
        days=[]
        for d in range(7):
            if w==52 and d>0:
                break
            n=(w*7+d)%9
            days.append({"date":str(start+dt.timedelta(days=w*7+d)),"weekday":d,"contributionCount":n})
        weeks.append({"contributionDays":days})
    cal={"weeks":weeks,"totalContributions":sum(d["contributionCount"] for wk in weeks for d in wk["contributionDays"])}
    user={"login":"NgoTanLoi01","followers":{"totalCount":42},"contributionsCollection":{"contributionCalendar":cal}}
    repos=[{"stargazerCount":4,"primaryLanguage":{"name":"PHP"}},{"stargazerCount":5,"primaryLanguage":{"name":"JavaScript"}},{"stargazerCount":0,"primaryLanguage":None}]
    return user,repos

class ProfileTests(unittest.TestCase):
    def test_render_fixture(self):
        user,repos=fixture()
        result=gen.render(user,repos)
        self.assertEqual(set(result),set(gen.FILES))
        for content in result.values():
            root=ET.fromstring(content)
            self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("42",result["github-stats.svg"])
        self.assertIn("PHP",result["top-languages.svg"])
        self.assertIn("50.0%",result["top-languages.svg"])
        self.assertIn(str(user["contributionsCollection"]["contributionCalendar"]["totalContributions"]),result["contribution-graph.svg"].replace(",",""))
        self.assertIn("animateTransform",result["snake.svg"])
        self.assertIn("repeatCount=\"indefinite\"",result["snake.svg"])

    def test_empty_and_escaped_data(self):
        user,repos=fixture()
        user["contributionsCollection"]["contributionCalendar"]={"weeks":[],"totalContributions":0}
        for content in gen.render(user,[]).values():
            ET.fromstring(content)
        repos=[{"stargazerCount":0,"primaryLanguage":{"name":"X & Y <Z>"}}]
        self.assertIn("X &amp; Y &lt;Z&gt;",gen.render(user,repos)["top-languages.svg"])

    def test_pagination(self):
        user,repos=fixture()
        p1={"user":{"repositories":{"nodes":repos[:2],"pageInfo":{"hasNextPage":True,"endCursor":"abc"}}}}
        p2={"user":{"repositories":{"nodes":repos[2:],"pageInfo":{"hasNextPage":False,"endCursor":None}}}}
        with patch.object(gen,"graphql",side_effect=[{"user":user},p1,p2]) as mock:
            got_user,got_repos=gen.fetch("mock","NgoTanLoi01")
            self.assertEqual(got_repos,repos)
            self.assertEqual(got_user,user)
            self.assertEqual(mock.call_args_list[-1].args[2]["cursor"],"abc")

    def test_placeholders_and_atomic_validation(self):
        with tempfile.TemporaryDirectory() as path:
            target=Path(path)
            gen.write_assets(gen.placeholders(),target)
            before=(target/gen.FILES[0]).read_bytes()
            broken=gen.placeholders()
            broken[gen.FILES[-1]]="<broken"
            with self.assertRaises(ET.ParseError):
                gen.write_assets(broken,target)
            self.assertEqual(before,(target/gen.FILES[0]).read_bytes())

    def test_streak(self):
        days=[{"date":f"2025-01-0{i+1}","contributionCount":n} for i,n in enumerate([0,1,2,0,1,1,1,0])]
        self.assertEqual(gen.streaks(days),(3,3))

    def test_readme_links_and_shipped_assets(self):
        readme=(ROOT/"README.md").read_text()
        for filename in gen.FILES:
            self.assertIn("./assets/"+filename,readme)
            ET.parse(ROOT/"assets"/filename)

if __name__=="__main__":
    unittest.main()
