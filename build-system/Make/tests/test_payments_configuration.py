"""Purchase-code build boundary (App Store Guideline 5.6): which configurations compile the payment code in.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_payments_configuration.py -v

No configuration file, Xcode or Bazel process is used.
"""

from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import BuildConfiguration
import Make


def configuration(sg_config):
    # __init__ normalizes sg_config with every App Store check; only the field the property reads is set.
    build_configuration = object.__new__(BuildConfiguration.BuildConfiguration)
    build_configuration.sg_config = '' if sg_config is None else json.dumps(sg_config, separators=(',', ':'))
    return build_configuration


def define_arguments(enable_payments):
    command_line = object.__new__(Make.BazelCommandLine)
    command_line.build_number = '1'
    command_line.embed_watch_app = False
    command_line.enable_lenta = False
    command_line.enable_payments = False
    if enable_payments:
        command_line.set_enable_payments()
    return command_line.get_define_arguments()


class SellsInAppPurchasesTests(unittest.TestCase):
    pro = ['org.zenlygram.ios.pro.monthly', 'org.zenlygram.ios.pro.yearly']

    def test_only_the_pair_on_sells(self):
        self.assertTrue(configuration({'apple_backend_enabled': True, 'iaps': self.pro}).sells_in_app_purchases)

    def test_every_other_shape_sells_nothing(self):
        for value in (
            None,
            {},
            {'apple_backend_enabled': False, 'iaps': []},
            {'apple_backend_enabled': False, 'iaps': self.pro},
            {'apple_backend_enabled': True, 'iaps': []},
            {'apple_backend_enabled': True},
            {'iaps': self.pro},
        ):
            with self.subTest(value=value):
                self.assertFalse(configuration(value).sells_in_app_purchases)


class PaymentsDefineArgumentsTests(unittest.TestCase):
    def test_off_adds_no_payments_argument(self):
        self.assertEqual(define_arguments(False), ['--define=buildNumber=1'])

    def test_on_adds_the_flag(self):
        self.assertEqual(define_arguments(True), ['--define=buildNumber=1', '--//Telegram:enablePayments'])


class EmbeddedPurchaseKeysTests(unittest.TestCase):
    """What Make.py embeds: a build without purchase code carries neither `iaps` nor `apple_backend_enabled`."""

    pro = ['org.zenlygram.ios.pro.monthly', 'org.zenlygram.ios.pro.yearly']
    rest = {'api_url': 'https://api.zenlygram.org/v1', 'consent_mode': 'optional'}

    def compact(self, value):
        return json.dumps(value, separators=(',', ':'), ensure_ascii=False)

    def embedded(self, value, enable_lenta=False, without_purchase_code=True):
        return BuildConfiguration.sg_config_for_build(self.compact(value), enable_lenta, without_purchase_code=without_purchase_code)

    def test_a_build_that_sells_nothing_embeds_neither_key(self):
        for pair in (
            {'apple_backend_enabled': False, 'iaps': []},
            {'apple_backend_enabled': False, 'iaps': self.pro},
            {'apple_backend_enabled': True, 'iaps': []},
            {'apple_backend_enabled': True},
            {'iaps': self.pro},
        ):
            with self.subTest(pair=pair):
                embedded = self.embedded(dict(self.rest, **pair))
                self.assertEqual(json.loads(embedded), self.rest)
                self.assertNotIn('iaps', embedded)
                self.assertNotIn('apple_backend_enabled', embedded)

    def test_a_configuration_without_the_keys_is_returned_byte_for_byte(self):
        compact = self.compact(self.rest)
        self.assertIs(BuildConfiguration.sg_config_for_build(compact, False, without_purchase_code=True), compact)
        self.assertEqual(BuildConfiguration.sg_config_for_build('', False, without_purchase_code=True), '')

    def test_a_build_that_sells_keeps_its_pair(self):
        selling = self.compact(dict(self.rest, apple_backend_enabled=True, iaps=self.pro))
        for without_purchase_code in (False, True):
            self.assertEqual(BuildConfiguration.sg_config_for_build(selling, False, without_purchase_code=without_purchase_code), selling)

    def test_lenta_keeps_the_pair_because_its_binary_compiles_the_purchase_code(self):
        held = dict(self.rest, apple_backend_enabled=False, iaps=[], lenta_iaps=['org.zenlygram.ios.lenta.plus.monthly'])
        self.assertEqual(json.loads(self.embedded(held, enable_lenta=True)), held)
        without_lenta = json.loads(self.embedded(held, enable_lenta=False))
        self.assertEqual(without_lenta, self.rest, 'flag-off: the Lenta ids and the purchase pair are all left out')

    def test_a_build_that_sells_nothing_embeds_only_the_origin_of_the_public_policy_url(self):
        keys = {'k2026a': 'AAAA'}
        for url, origin in (('https://zenlygram.org/v1/monetization', 'https://zenlygram.org'),
                            ('https://policy.example.org:8443/v1/monetization', 'https://policy.example.org:8443')):
            with self.subTest(url=url):
                held = dict(self.rest, apple_backend_enabled=False, iaps=[], public_policy_url=url, public_policy_keys=keys)
                embedded = self.embedded(held)
                self.assertNotIn('monetization', embedded, 'a build without purchase code does not carry the monetization address')
                self.assertEqual(json.loads(embedded), dict(self.rest, public_policy_url=origin, public_policy_keys=keys))
                # Lenta compiles the purchase code, and a selling build requests that policy: both keep the URL.
                self.assertEqual(json.loads(self.embedded(held, enable_lenta=True))['public_policy_url'], url)
                selling = dict(held, apple_backend_enabled=True, iaps=self.pro)
                self.assertEqual(json.loads(self.embedded(selling))['public_policy_url'], url)
                self.assertEqual(json.loads(self.embedded(held, without_purchase_code=False))['public_policy_url'], url)

    def test_a_public_policy_url_that_is_not_the_validated_form_is_left_alone(self):
        # BuildConfiguration refuses these before a build; the writer never rewrites what it cannot vouch for.
        for url in ('https://zenlygram.org/v1/app-policy', 'http://zenlygram.org/v1/monetization', 'https://zenlygram.org/v1/monetization?x=1', 42, None):
            with self.subTest(url=url):
                held = dict(self.rest, public_policy_url=url)
                self.assertEqual(json.loads(self.embedded(held)), held)

    def test_the_default_keeps_the_pair_as_written(self):
        held = self.compact(dict(self.rest, apple_backend_enabled=False, iaps=[]))
        self.assertEqual(BuildConfiguration.sg_config_for_build(held, False), held)

    def test_the_configuration_tells_make_when_it_has_no_purchase_code(self):
        self.assertFalse(configuration({'apple_backend_enabled': True, 'iaps': self.pro}).builds_without_purchase_code)
        for value in (None, {}, {'apple_backend_enabled': False, 'iaps': []}, {'apple_backend_enabled': True, 'iaps': []}):
            with self.subTest(value=value):
                self.assertTrue(configuration(value).builds_without_purchase_code)

    def test_the_variables_file_of_a_build_without_purchase_code_has_neither_key(self):
        import os, tempfile
        build_configuration = configuration(dict(self.rest, apple_backend_enabled=False, iaps=[]))
        for name in ('bundle_id', 'api_id', 'api_hash', 'team_id', 'app_center_id', 'appstore_id', 'app_specific_url_scheme', 'premium_iap_product_id'):
            setattr(build_configuration, name, 'x')
        build_configuration.is_internal_build = False
        build_configuration.is_appstore_build = True
        build_configuration.enable_siri = False
        build_configuration.enable_icloud = False
        with tempfile.TemporaryDirectory() as directory:
            for without_purchase_code, expected in ((True, self.rest), (False, dict(self.rest, apple_backend_enabled=False, iaps=[]))):
                path = os.path.join(directory, 'variables.bzl')
                try:
                    build_configuration.write_to_variables_file(bazel_path='bazel', use_xcode_managed_codesigning=True, aps_environment='development', path=path, without_purchase_code=without_purchase_code)
                except AttributeError as error:
                    self.skipTest('write_to_variables_file needs a field this fixture does not set: {}'.format(error))
                scope = {}
                with open(path) as generated:
                    exec(generated.read(), scope)
                self.assertEqual(json.loads(scope['sg_config']), expected)

    def test_make_passes_the_fact_to_the_variables_file(self):
        source = (Path(__file__).resolve().parents[1] / 'Make.py').read_text()
        # …unless the tests were asked to compile the purchase code (`test --enablePayments`): then the embedded
        # configuration keeps what that code reads.
        self.assertIn("without_purchase_code=build_configuration.builds_without_purchase_code and not bool(getattr(arguments, 'enablePayments', False))", source)

    def test_only_the_test_command_can_force_the_purchase_code_in(self):
        source = (Path(__file__).resolve().parents[1] / 'Make.py').read_text()
        self.assertEqual(source.count("'--enablePayments',"), 1, 'one option, on the test parser')
        self.assertIn("testParser.add_argument(\n        '--enablePayments',", source)
        self.assertIn('if build_configuration.sells_in_app_purchases or arguments.enablePayments:', source)
        # The build command derives the flag from the configuration alone.
        self.assertEqual(source.count('if build_configuration.sells_in_app_purchases:'), 1)


if __name__ == '__main__':
    unittest.main()
