#!/usr/bin/env python3
"""Zenlygram — the purpose strings of a lite build (docs/lite.md, "Call Recording").

A lite build has no call recording, so its microphone purpose string must not name it: iOS shows that text in the
permission prompt, and a prompt that promises a feature the app does not have reads as a feature hidden from review
(App Store Guideline 5.6). The full build keeps its texts; a lite build gets copies of the string tables with only
the microphone text replaced, made by this tool from the same sources at build time (Telegram/BUILD):

  * `Telegram/Telegram-iOS/<lang>.lproj/InfoPlist.strings`, key `NSMicrophoneUsageDescription`, in every language
    (`LITE_MICROPHONE_USAGE` below);
  * `Telegram/Telegram-iOS/en.lproj/Localizable.strings`, key `InfoPlist.NSMicrophoneUsageDescription` (the en table's
    mirror of the same text, which the app also carries in PresentationStrings), with the English text.

The Info.plist value itself comes from Telegram/BUILD's `MicrophoneUsageInfoPlist` fragment, which selects its lite
text the same way. A copy fails to build when its source has no such line, has it twice, or is a language this table
lacks: a new InfoPlist.strings language needs its lite text here first.

  lite-purpose-strings.py infoplist <lang> <in> <out>   the InfoPlist.strings with the lite microphone text
  lite-purpose-strings.py localizable <in> <out>        the en Localizable.strings with the lite mirror
"""
import os
import re
import sys

INFO_PLIST_KEY = 'NSMicrophoneUsageDescription'
LOCALIZABLE_KEY = 'InfoPlist.NSMicrophoneUsageDescription'

# The microphone purpose string of a lite build, per InfoPlist.strings language: the full build's text without the
# call recordings (the full text is in Telegram/Telegram-iOS/<lang>.lproj/InfoPlist.strings). Each text names calls
# once, as calls you make (a verb), and never inside a list the word for recording governs: Korean "통화, 음성 메시지와
# … 비디오의 녹음" reads as "recording of calls, voice messages and videos". The phrase that names them is in
# LITE_CALL_PHRASES of build-system/Make/tests/test_lite_call_recording.py, which holds every text to that.
LITE_MICROPHONE_USAGE = {
    'ar': 'نحتاج ذلك لتتمكن من إجراء المكالمات، وتسجيل الرسائل الصوتية والفيديوهات بالصوت ومشاركتها.',
    'be': 'Нам неабходны гэты дазвол, каб вы маглі тэлефанаваць, запісваць і абагульваць галасавыя паведамленні і відэа з гукам.',
    'ca': 'Ens cal això perquè pugueu fer trucades, així com enregistrar i compartir missatges de veu i vídeos amb so.',
    'de': 'Brauchen wir, damit du Anrufe tätigen sowie Sprachnachrichten und Videos mit Ton aufnehmen und teilen kannst.',
    'en': 'We need this so that you can make calls and record and share voice messages and videos with sound.',
    'es': 'Es requerido para que puedas hacer llamadas, así como grabar y compartir mensajes de voz y vídeos con sonido.',
    'fa': 'ما به این دسترسی نیاز داریم تا بتوانید تماس بگیرید و پیام\u200cهای صوتی و ویدیوهای صدادار را ضبط کرده و به اشتراک بگذارید.',
    'fr': 'Nous en avons besoin pour que vous puissiez passer des appels, ainsi qu\'enregistrer et partager des messages vocaux et des vidéos avec du son.',
    'id': 'Kami butuh hal ini agar Anda dapat melakukan panggilan, serta merekam dan berbagi pesan suara dan video dengan suara.',
    'it': 'Ci serve per farti fare chiamate, nonché registrare e condividere messaggi vocali e video con il sonoro.',
    'ko': '통화를 하고, 음성 메시지와 소리가 있는 비디오를 녹음하고 공유하기 위하여 필요합니다.',
    'ms': 'Kita perlu ini agar anda boleh membuat panggilan, serta rekod dan kongsi mesej suara dan video dengan suara.',
    'nl': 'We hebben dit nodig zodat je kunt bellen en spraakberichten en video\'s met geluid kunt opnemen en delen.',
    'pl': 'Potrzebujemy tego, aby można było prowadzić rozmowy oraz nagrywać i udostępniać wiadomości głosowe i wideo z dźwiękiem.',
    'pt': 'Precisamos disso para que você possa fazer chamadas, além de gravar e compartilhar mensagens de voz e vídeos com som.',
    'ru': 'Это необходимо, чтобы вы могли совершать звонки, записывать и отправлять голосовые сообщения и видео со звуком.',
    'tr': 'Arama yapabilmeniz, sesli mesajları ve sesli videoları kaydedip paylaşabilmeniz için buna ihtiyacımız var.',
    'uk': 'Нам це потрібно, щоб ви могли телефонувати, записувати та надсилати голосові повідомлення й відео зі звуком.',
    'uz': 'Bu bizga qoʻngʻiroq qilishingiz, ovozli xabarlar va tovushli videolarni yozib olib ulashishingiz uchun kerak.',
}


def escape(value):
    """`value` as the inside of a double-quoted .strings literal."""
    return value.replace('\\', '\\\\').replace('"', '\\"')


def replace_value(text, key, value):
    """`text` (a .strings table) with the one `"key" = "...";` line's value replaced; fails on none or several."""
    pattern = re.compile(r'^(\s*"' + re.escape(key) + r'"\s*=\s*)"(?:[^"\\]|\\.)*"(\s*;.*)$', re.MULTILINE)
    matches = pattern.findall(text)
    if len(matches) != 1:
        raise ValueError('expected one "{}" line, found {}'.format(key, len(matches)))
    return pattern.sub(lambda match: match.group(1) + '"' + escape(value) + '"' + match.group(2), text)


def lite_info_plist_strings(text, language):
    if language not in LITE_MICROPHONE_USAGE:
        raise ValueError('no lite microphone text for "{}": add it to LITE_MICROPHONE_USAGE'.format(language))
    return replace_value(text, INFO_PLIST_KEY, LITE_MICROPHONE_USAGE[language])


def lite_localizable_strings(text):
    return replace_value(text, LOCALIZABLE_KEY, LITE_MICROPHONE_USAGE['en'])


def copy(source, destination, transform):
    with open(source, encoding='utf-8') as handle:
        text = handle.read()
    result = transform(text)
    directory = os.path.dirname(destination)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(destination, 'w', encoding='utf-8', newline='') as handle:
        handle.write(result)


def main(argv):
    try:
        if len(argv) == 5 and argv[1] == 'infoplist':
            copy(argv[3], argv[4], lambda text: lite_info_plist_strings(text, argv[2]))
            return 0
        if len(argv) == 4 and argv[1] == 'localizable':
            copy(argv[2], argv[3], lite_localizable_strings)
            return 0
    except ValueError as error:
        sys.stderr.write('lite-purpose-strings.py: {}: {}\n'.format(argv[-2], error))
        return 1
    sys.stderr.write(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
