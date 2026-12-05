"""The few texts the hub writes into the notifications themselves, in Home Assistant's language."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

# key: acknowledge (the button of a critical notification), digest (the digest's title), more (lines left out),
# snooze ("Remind me later" button), burst (the summary of a burst of one source).
TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "acknowledge": "Acknowledge",
        "digest": "Digest · {n}",
        "more": "+{n} more",
        "snooze": "Remind in {n} min",
        "burst": "{n} more notifications from {source}",
    },
    "fr": {
        "acknowledge": "Acquitter",
        "digest": "Résumé · {n}",
        "more": "+{n} autres",
        "snooze": "Rappeler dans {n} min",
        "burst": "{n} notifications de plus de {source}",
    },
    "de": {
        "acknowledge": "Bestätigen",
        "digest": "Zusammenfassung · {n}",
        "more": "+{n} weitere",
        "snooze": "In {n} Min. erinnern",
        "burst": "{n} weitere Benachrichtigungen von {source}",
    },
    "es": {
        "acknowledge": "Confirmar",
        "digest": "Resumen · {n}",
        "more": "+{n} más",
        "snooze": "Recordar en {n} min",
        "burst": "{n} notificaciones más de {source}",
    },
    "it": {
        "acknowledge": "Conferma",
        "digest": "Riepilogo · {n}",
        "more": "+{n} altre",
        "snooze": "Ricorda tra {n} min",
        "burst": "Altre {n} notifiche da {source}",
    },
    "nl": {
        "acknowledge": "Bevestigen",
        "digest": "Overzicht · {n}",
        "more": "+{n} meer",
        "snooze": "Herinner over {n} min",
        "burst": "{n} meldingen meer van {source}",
    },
    "pt": {
        "acknowledge": "Confirmar",
        "digest": "Resumo · {n}",
        "more": "+{n} mais",
        "snooze": "Lembrar em {n} min",
        "burst": "Mais {n} notificações de {source}",
    },
    "pl": {
        "acknowledge": "Potwierdź",
        "digest": "Podsumowanie · {n}",
        "more": "+{n} więcej",
        "snooze": "Przypomnij za {n} min",
        "burst": "{n} kolejnych powiadomień z {source}",
    },
    "sr": {
        "acknowledge": "Потврди",
        "digest": "Преглед · {n}",
        "more": "+{n} још",
        "snooze": "Подсети за {n} мин",
        "burst": "Још {n} обавештења од {source}",
    },
    "sr-Latn": {
        "acknowledge": "Potvrdi",
        "digest": "Pregled · {n}",
        "more": "+{n} još",
        "snooze": "Podseti za {n} min",
        "burst": "Još {n} obaveštenja od {source}",
    },
    "ro": {
        "acknowledge": "Confirmă",
        "digest": "Rezumat · {n}",
        "more": "+{n} în plus",
        "snooze": "Amintește în {n} min",
        "burst": "Încă {n} notificări de la {source}",
    },
    "da": {
        "acknowledge": "Bekræft",
        "digest": "Oversigt · {n}",
        "more": "+{n} flere",
        "snooze": "Påmind om {n} min",
        "burst": "{n} notifikationer mere fra {source}",
    },
    "sv": {
        "acknowledge": "Bekräfta",
        "digest": "Sammanfattning · {n}",
        "more": "+{n} till",
        "snooze": "Påminn om {n} min",
        "burst": "{n} aviseringar till från {source}",
    },
    "bg": {
        "acknowledge": "Потвърди",
        "digest": "Обобщение · {n}",
        "more": "+{n} още",
        "snooze": "Напомни след {n} мин",
        "burst": "Още {n} известия от {source}",
    },
    "ru": {
        "acknowledge": "Подтвердить",
        "digest": "Сводка · {n}",
        "more": "+{n} ещё",
        "snooze": "Напомнить через {n} мин",
        "burst": "Ещё {n} уведомлений от {source}",
    },
    "uk": {
        "acknowledge": "Підтвердити",
        "digest": "Підсумок · {n}",
        "more": "+{n} ще",
        "snooze": "Нагадати через {n} хв",
        "burst": "Ще {n} сповіщень від {source}",
    },
    "hu": {
        "acknowledge": "Nyugtázás",
        "digest": "Összefoglaló · {n}",
        "more": "+{n} további",
        "snooze": "Emlékeztess {n} perc múlva",
        "burst": "Még {n} értesítés innen: {source}",
    },
    "sk": {
        "acknowledge": "Potvrdiť",
        "digest": "Prehľad · {n}",
        "more": "+{n} ďalších",
        "snooze": "Pripomenúť o {n} min",
        "burst": "Ďalších {n} upozornení z {source}",
    },
    "cs": {
        "acknowledge": "Potvrdit",
        "digest": "Přehled · {n}",
        "more": "+{n} dalších",
        "snooze": "Připomenout za {n} min",
        "burst": "Dalších {n} oznámení z {source}",
    },
    "sl": {
        "acknowledge": "Potrdi",
        "digest": "Povzetek · {n}",
        "more": "+{n} več",
        "snooze": "Opomni čez {n} min",
        "burst": "Še {n} obvestil iz {source}",
    },
    "lv": {
        "acknowledge": "Apstiprināt",
        "digest": "Kopsavilkums · {n}",
        "more": "+{n} vēl",
        "snooze": "Atgādināt pēc {n} min",
        "burst": "Vēl {n} paziņojumi no {source}",
    },
    "el": {
        "acknowledge": "Επιβεβαίωση",
        "digest": "Σύνοψη · {n}",
        "more": "+{n} ακόμη",
        "snooze": "Υπενθύμιση σε {n} λεπτά",
        "burst": "{n} ακόμη ειδοποιήσεις από {source}",
    },
}


def text(hass: HomeAssistant, key: str, lang: str | None = None, **values: object) -> str:
    """The text in `lang` (the recipient's), else Home Assistant's language (its exact code, then its base language,
    then English)."""
    language = str(lang or hass.config.language or "en")
    table = TEXTS.get(language) or TEXTS.get(language.split("-")[0]) or TEXTS["en"]
    template = table.get(key, TEXTS["en"][key])
    for name, value in values.items():
        template = template.replace("{" + name + "}", str(value))
    return template
