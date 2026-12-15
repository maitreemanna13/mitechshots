import unittest
from connectors import ApiReader, FakeApi, FakeTopic, FileReader, TopicReader
from onboard import guess, onboard, profile


class Onboarding(unittest.TestCase):
    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            onboard({'kind': 'sftp_xml'}, lambda: None)

    def test_api_pages_and_retry(self):
        api = FakeApi([{'id': i} for i in range(10)])
        rows, state, _ = onboard({'kind': 'api'}, lambda: ApiReader(api))
        self.assertEqual((len(rows), api.calls, state['retries']), (10, 4, 1))

    def test_api_gives_up(self):
        class Always429(FakeApi):
            def get(self, token):
                return 429, None, None
        with self.assertRaises(RuntimeError):
            ApiReader(Always429([]), max_retries=2).read({})

    def test_topic_reads_only_new(self):
        t = FakeTopic()
        for i in range(4):
            t.send(i % 2, {'id': i})
        _, state, _ = onboard({'kind': 'topic'}, lambda: TopicReader(t))
        t.send(0, {'id': 9})
        rows, state, _ = onboard({'kind': 'topic'}, lambda: TopicReader(t), state)
        self.assertEqual((rows, state['offsets']), ([{'id': 9}], {0: 3, 1: 2}))

    def test_profile(self):
        self.assertEqual(guess(['1', '2', 'n/a', '4', '5'])[0], 'text')
        self.assertEqual(guess([1, 2, None])[0], 'integer')
        p = profile(FileReader('a,b\n1,x\n1,y\n').read({})[0])
        self.assertEqual([c['candidate_key'] for c in p], [False, True])


if __name__ == '__main__':
    unittest.main()
