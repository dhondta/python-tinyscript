"""Notification feature module assets' tests.

"""
from tinyscript import *
from tinyscript.features.notify import set_notify_items

from utils import *


NOTIFICATION_TIMEOUT = 1
NOTIFICATION_LEVEL   = 10  # logging.DEBUG


class TestNotify(TestCase):
    @classmethod
    def setUpClass(cls):
        # collect ProxyArgumentParser object reference from the scope of tinyscript to reuse it afterwards (as it will
        #  be overwritten with the reference of a real parser each time initialize(...) is called)
        cls.argv = sys.argv[1:]  # backup input arguments
        sys.argv[1:] = ["--notify"]
        initialize()
    
    @classmethod
    def tearDownClass(cls):
        sys.argv[1:] = cls.argv  # restore input arguments
        for h in logger.handlers[:]:
            if h.__class__.__name__ == "NotificationHandler":
                logger.handlers.remove(h)
    
    def test_notify_setup(self):
        g = globals().keys()
        self.assertTrue(args.notify)
        self.assertIn("notify", g)
    
    def test_notifications(self):
        # simulated, so that running the tests does not display anything on the desktop
        with mock_patch.object(sys.modules['tinyscript.helpers.notify'], "plyer") as plyer:
            logger.info("test message")
            logger.warning("test message")
            logger.error("test message")
        calls = plyer.notification.method_calls
        self.assertEqual(len(calls), 3)
        for call, level in zip(calls, ["info", "warning", "error"]):
            values = [*call.args, *call.kwargs.values()]
            self.assertIn("test message", values)
            if not WINDOWS:  # the icon is converted on Windows
                self.assertTrue(any(str(v).endswith(f"{level}.png") for v in values))
        g = globals()
        g['NOTIFICATION_TIMEOUT'] = "BAD"
        self.assertRaises(ValueError, set_notify_items, g)
        g['NOTIFICATION_TIMEOUT'] = 1
        g['NOTIFICATION_LEVEL']   = -1
        self.assertRaises(ValueError, set_notify_items, g)
        g['NOTIFICATION_LEVEL']   = 10
        g['NOTIFICATION_ICONS_PATH'] = "/path/does/not/exist"
        self.assertRaises(ValueError, set_notify_items, g)
    
    def test_linux_notifications_with_notify_send(self):
        from plyer.platforms.linux.notification import NotifySendNotification
        from types import SimpleNamespace
        module, plyer = sys.modules['tinyscript.helpers.notify'], SimpleNamespace(notification=NotifySendNotification())
        with mock_patch.object(module, "WINDOWS", False), mock_patch.object(module, "LINUX", True), \
             mock_patch.object(module, "plyer", plyer), mock_patch("subprocess.call") as call:
            module.notify("title", "message", "app", "/path/to/icon.png", 3)
        command = call.call_args[0][0]
        self.assertEqual(command[:3], ["notify-send", "title", "message"])
        for option, value in [("-i", "/path/to/icon.png"), ("-a", "app"), ("-t", "3000")]:
            self.assertEqual(command[command.index(option) + 1], value)
    
    def test_windows_notifications(self):
        from types import SimpleNamespace
        module, calls = sys.modules['tinyscript.helpers.notify'], []
        png = join(dirname(sys.modules['tinyscript.features.notify'].__file__), "warning.png")
        plyer = SimpleNamespace(notification=SimpleNamespace(notify=lambda *a: calls.append(a)))
        with mock_patch.object(module, "WINDOWS", True), mock_patch.object(module, "LINUX", False), \
             mock_patch.object(module, "plyer", plyer):
            for icon in [png, png, "does_not_exist", ""]:
                module.notify("t" * 100, "m" * 300, "a" * 200, icon)
        self.assertEqual([len(s) for s in calls[0][:3]], [63, 255, 127])
        icons = [c[3] for c in calls]
        self.assertEqual(icons, [icons[0], icons[0], "", ""])
        with open(icons[0], 'rb') as f:
            self.assertEqual(f.read(8), b"\0\0\1\0\1\0\x20\x20")  # ICO format, with one image of 32x32 pixels
    
    def test_send_mail(self):
        from email import message_from_string
        from unittest.mock import MagicMock
        module, path = sys.modules['tinyscript.helpers.notify'], sys.modules['tinyscript.features.notify'].__file__
        path = join(dirname(path), "warning.png")
        # simulate that the submodules of email were not imported yet, so that send_mail has to import them itself
        names = ["email.encoders", "email.mime", "email.mime.base", "email.mime.multipart", "email.mime.text"]
        import email
        smtp = MagicMock()  # given explicitly, as mock_patch would take the lazily loaded module for an async object
        with mock_patch.dict(sys.modules), mock_patch.dict(vars(email)), mock_patch.object(module, "smtplib", smtp):
            for name in names:
                sys.modules.pop(name, None)
            for name in ["encoders", "mime"]:
                vars(email).pop(name, None)
            module.send_mail("me@gmail.com", "you@example.com", "subject", "body", path, auth=("me@gmail.com", "pswd"))
        smtp.SMTP.assert_called_once_with("smtp.gmail.com", 587)
        session = smtp.SMTP.return_value
        session.starttls.assert_called_once_with()
        session.login.assert_called_once_with("me@gmail.com", "pswd")
        sender, recipient, content = session.sendmail.call_args[0]
        self.assertEqual((sender, recipient), ("me@gmail.com", "you@example.com"))
        message = message_from_string(content)
        self.assertEqual(message['Subject'], "subject")
        body, attachment = message.get_payload()
        self.assertEqual(body.get_payload(), "body")
        self.assertEqual((attachment.get_content_type(), attachment.get_filename()), ("image/png", "warning.png"))
        with open(path, 'rb') as f:
            self.assertEqual(attachment.get_payload(decode=True), f.read())
