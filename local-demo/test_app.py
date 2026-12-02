import re
import unittest
from http.server import HTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from app import Demo, handler_for


class LocalAppTests(unittest.TestCase):
    def test_incident_lifecycle_over_http(self):
        with HTTPServer(("127.0.0.1", 0), handler_for(Demo())) as server:
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                root = f"http://127.0.0.1:{server.server_port}/"
                with urlopen(root, timeout=4) as response:
                    page = response.read().decode()
                token = re.search(r'name="token" value="([^"]+)"', page)[1]

                def post(action, **fields):
                    data = urlencode({"token": token, "action": action} | fields).encode()
                    with urlopen(root, data=data, timeout=4) as response:
                        return response.read().decode()

                first_scan = post("scan")
                self.assertIn("<strong>1</strong> Escalated", first_scan)
                self.assertIn("Last overdue scan · 1 incident escalated.", first_scan)
                second_scan = post("scan")
                self.assertIn("<strong>1</strong> Escalated", second_scan)
                self.assertIn("Last overdue scan · No new escalations.", second_scan)
                self.assertIn("&lt;test&gt;", post("report", title="<test>"))
                incident = {"incident": "INC-003"}
                post("assign", **incident)
                post("acknowledge", **incident)
                post("submit", notes="First inspection", **incident)
                post("return", revision=1, notes="Confirm load test", **incident)
                post("submit", notes="Load test complete", **incident)
                with self.assertRaises(HTTPError) as stale:
                    post("approve", revision=1, **incident)
                self.assertEqual(stale.exception.code, 400)
                stale.exception.close()
                page = post("approve", revision=2, **incident)
                self.assertIn("Revision 1 · Returned", page)
                self.assertIn("Revision 2 · Approved", page)
                self.assertIn("<strong>1</strong> Closed", page)
                with self.assertRaises(HTTPError) as denied:
                    post("scan", token="invalid")
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
