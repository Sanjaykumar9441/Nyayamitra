from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Literal

TemplateType = Literal["rti", "consumer_grievance"]
Language = Literal["en", "te"]


@dataclass(frozen=True, slots=True)
class TemplateField:
    key: str
    labels: dict[Language, str]
    required: bool
    help_texts: dict[Language, str]


@dataclass(frozen=True, slots=True)
class DraftTemplate:
    template_type: TemplateType
    version: str
    jurisdiction: str
    titles: dict[Language, str]
    descriptions: dict[Language, str]
    fields: tuple[TemplateField, ...]
    warnings: dict[Language, tuple[str, ...]]


TEMPLATES: dict[TemplateType, DraftTemplate] = {
    "rti": DraftTemplate(
        template_type="rti",
        version="1.0.0",
        jurisdiction="India; confirm applicable jurisdiction and receiving authority.",
        titles={"en": "Information request draft", "te": "సమాచార అభ్యర్థన ముసాయిదా"},
        descriptions={
            "en": "A general structure for describing information you want to request.",
            "te": "మీరు కోరే సమాచారాన్ని వివరించడానికి సాధారణ నమూనా.",
        },
        fields=(
            TemplateField(
                "applicant_name",
                {"en": "Applicant name", "te": "దరఖాస్తుదారు పేరు"},
                True,
                {
                    "en": "Enter the name to appear on this draft.",
                    "te": "ఈ ముసాయిదాలో చూపాల్సిన పేరు నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "applicant_address",
                {"en": "Applicant address", "te": "దరఖాస్తుదారు చిరునామా"},
                True,
                {
                    "en": "Enter a correspondence address if you choose to include one.",
                    "te": "చేర్చాలనుకుంటే ఉత్తరాల చిరునామా నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "public_authority",
                {"en": "Receiving authority or department", "te": "సంబంధిత అధికారం లేదా శాఖ"},
                True,
                {
                    "en": "Confirm which authority may hold the information.",
                    "te": "సమాచారం ఏ అధికారం వద్ద ఉండవచ్చో నిర్ధారించండి.",
                },
            ),
            TemplateField(
                "information_requested",
                {"en": "Information requested", "te": "కోరుతున్న సమాచారం"},
                True,
                {
                    "en": "Describe the records or information you are seeking.",
                    "te": "మీరు కోరుతున్న రికార్డులు లేదా సమాచారాన్ని వివరించండి.",
                },
            ),
            TemplateField(
                "contact_details",
                {"en": "Optional contact details", "te": "ఐచ్ఛిక సంప్రదింపు వివరాలు"},
                False,
                {
                    "en": "Include only details you are comfortable sharing.",
                    "te": "మీరు పంచుకోవడానికి ఇష్టపడే వివరాలనే చేర్చండి.",
                },
            ),
            TemplateField(
                "date",
                {"en": "Date", "te": "తేదీ"},
                False,
                {
                    "en": "Enter the date you want displayed on the draft.",
                    "te": "ముసాయిదాలో చూపించాలనుకునే తేదీ నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "attachments",
                {"en": "Attachments you may include", "te": "చేర్చే జోడింపులు"},
                False,
                {
                    "en": "List any documents you plan to include; this does not attach files.",
                    "te": "చేర్చాలని భావించే పత్రాలను జాబితా చేయండి; ఇది ఫైళ్లను జతచేయదు.",
                },
            ),
        ),
        warnings={
            "en": (
                "General template; not reviewed by a qualified legal professional.",
                "Confirm the correct authority and current filing process, "
                "any official form or fee, "
                "and any signature or attachment requirements.",
                "This draft is not submitted automatically. Review every field before use.",
            ),
            "te": (
                "ఇది సాధారణ నమూనా; అర్హత కలిగిన న్యాయ నిపుణుడు సమీక్షించలేదు.",
                "సరైన అధికారం, ప్రస్తుత దాఖలు విధానం, అధికారిక ఫారం లేదా రుసుము, సంతకం లేదా "
                "జోడింపుల అవసరాలను నిర్ధారించండి.",
                "ఈ ముసాయిదా స్వయంచాలకంగా సమర్పించబడదు. ఉపయోగించే ముందు ప్రతి వివరాన్ని పరిశీలించండి.",
            ),
        },
    ),
    "consumer_grievance": DraftTemplate(
        template_type="consumer_grievance",
        version="1.0.0",
        jurisdiction="India; confirm applicable jurisdiction and receiving channel.",
        titles={"en": "Consumer grievance draft", "te": "వినియోగదారు ఫిర్యాదు ముసాయిదా"},
        descriptions={
            "en": "A general structure for recording a consumer concern and requested response.",
            "te": "వినియోగదారు సమస్యను మరియు కోరే స్పందనను నమోదు చేయడానికి సాధారణ నమూనా.",
        },
        fields=(
            TemplateField(
                "applicant_name",
                {"en": "Your name", "te": "మీ పేరు"},
                True,
                {
                    "en": "Enter the name to appear on this draft.",
                    "te": "ఈ ముసాయిదాలో చూపాల్సిన పేరు నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "applicant_address",
                {"en": "Your address", "te": "మీ చిరునామా"},
                True,
                {
                    "en": "Enter a correspondence address if you choose to include one.",
                    "te": "చేర్చాలనుకుంటే ఉత్తరాల చిరునామా నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "recipient",
                {"en": "Recipient or organization", "te": "స్వీకర్త లేదా సంస్థ"},
                True,
                {
                    "en": "Name the business or recipient you want to contact.",
                    "te": "మీరు సంప్రదించాలనుకునే వ్యాపారం లేదా స్వీకర్త పేరు నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "product_service",
                {"en": "Product or service", "te": "ఉత్పత్తి లేదా సేవ"},
                True,
                {
                    "en": "Describe the product or service involved.",
                    "te": "సంబంధిత ఉత్పత్తి లేదా సేవను వివరించండి.",
                },
            ),
            TemplateField(
                "issue_summary",
                {"en": "What happened", "te": "ఏం జరిగింది"},
                True,
                {
                    "en": "Describe the events in your own words.",
                    "te": "జరిగిన విషయాలను మీ మాటల్లో వివరించండి.",
                },
            ),
            TemplateField(
                "desired_response",
                {"en": "Response you are requesting", "te": "మీరు కోరుతున్న స్పందన"},
                True,
                {
                    "en": "Describe the response you would like the recipient to consider.",
                    "te": "స్వీకర్త పరిశీలించాలని మీరు కోరే స్పందనను వివరించండి.",
                },
            ),
            TemplateField(
                "date",
                {"en": "Relevant date (optional)", "te": "సంబంధిత తేదీ (ఐచ్ఛికం)"},
                False,
                {
                    "en": "Enter a date only if it is relevant to your account.",
                    "te": "మీ వివరాలకు సంబంధితమైతే మాత్రమే తేదీ నమోదు చేయండి.",
                },
            ),
            TemplateField(
                "attachments",
                {"en": "Attachments you may include", "te": "చేర్చే జోడింపులు"},
                False,
                {
                    "en": "List any documents you plan to include; this does not attach files.",
                    "te": "చేర్చాలని భావించే పత్రాలను జాబితా చేయండి; ఇది ఫైళ్లను జతచేయదు.",
                },
            ),
        ),
        warnings={
            "en": (
                "General template; not reviewed by a qualified legal professional.",
                "Confirm the appropriate recipient, jurisdiction and current process, "
                "including any "
                "official form, fee, signature or attachment requirement.",
                "This draft is not submitted automatically. Review every field before use.",
            ),
            "te": (
                "ఇది సాధారణ నమూనా; అర్హత కలిగిన న్యాయ నిపుణుడు సమీక్షించలేదు.",
                "సరైన స్వీకర్త, అధికార పరిధి మరియు ప్రస్తుత విధానం, అధికారిక ఫారం, రుసుము, "
                "సంతకం లేదా జోడింపుల అవసరాలను నిర్ధారించండి.",
                "ఈ ముసాయిదా స్వయంచాలకంగా సమర్పించబడదు. ఉపయోగించే ముందు ప్రతి వివరాన్ని పరిశీలించండి.",
            ),
        },
    ),
}


def normalize_fields(template: DraftTemplate, fields: dict[str, str]) -> dict[str, str]:
    known_keys = {field.key for field in template.fields}
    unknown_keys = set(fields) - known_keys
    if unknown_keys:
        raise ValueError(f"Unknown template field(s): {', '.join(sorted(unknown_keys))}")

    normalized: dict[str, str] = {}
    for key, value in fields.items():
        cleaned = "".join(
            character
            for character in value.replace("\x00", "")
            if character in "\n\r\t" or unicodedata.category(character) != "Cc"
        ).strip()
        normalized[key] = cleaned
    if sum(len(value) for value in normalized.values()) > 20000:
        raise ValueError("Draft fields must total 20000 characters or fewer")
    return normalized


def get_completeness(
    template: DraftTemplate,
    language: Language,
    fields: dict[str, str],
) -> dict[str, object]:
    missing = [
        field.labels[language]
        for field in template.fields
        if field.required and not fields.get(field.key, "").strip()
    ]
    return {
        "complete": not missing,
        "missing_fields": missing,
        "warnings": list(template.warnings[language]),
    }


def render_draft(template: DraftTemplate, language: Language, fields: dict[str, str]) -> str:
    def value(key: str) -> str:
        field = next(field for field in template.fields if field.key == key)
        return fields.get(key, "").strip() or f"[{field.labels[language]}]"

    if template.template_type == "rti" and language == "en":
        sections = [
            f"To: {value('public_authority')}",
            "Subject: Request for information",
            "",
            "Applicant: " + value("applicant_name"),
            "Address: " + value("applicant_address"),
            "Contact details: " + (fields.get("contact_details", "").strip() or "[Optional]"),
            "",
            "Information requested:",
            value("information_requested"),
            "",
            "Date: " + (fields.get("date", "").strip() or "[Date]"),
            "Attachments: " + (fields.get("attachments", "").strip() or "[Optional]"),
        ]
    elif template.template_type == "rti":
        sections = [
            f"కు: {value('public_authority')}",
            "విషయం: సమాచార అభ్యర్థన",
            "",
            "దరఖాస్తుదారు: " + value("applicant_name"),
            "చిరునామా: " + value("applicant_address"),
            "సంప్రదింపు వివరాలు: " + (fields.get("contact_details", "").strip() or "[ఐచ్ఛికం]"),
            "",
            "కోరుతున్న సమాచారం:",
            value("information_requested"),
            "",
            "తేదీ: " + (fields.get("date", "").strip() or "[తేదీ]"),
            "జోడింపులు: " + (fields.get("attachments", "").strip() or "[ఐచ్ఛికం]"),
        ]
    elif language == "en":
        sections = [
            f"To: {value('recipient')}",
            "Subject: Consumer grievance",
            "",
            "Name: " + value("applicant_name"),
            "Address: " + value("applicant_address"),
            "Product or service: " + value("product_service"),
            "Relevant date: " + (fields.get("date", "").strip() or "[Optional]"),
            "",
            "What happened:",
            value("issue_summary"),
            "",
            "Response requested:",
            value("desired_response"),
            "",
            "Attachments: " + (fields.get("attachments", "").strip() or "[Optional]"),
        ]
    else:
        sections = [
            f"కు: {value('recipient')}",
            "విషయం: వినియోగదారు ఫిర్యాదు",
            "",
            "పేరు: " + value("applicant_name"),
            "చిరునామా: " + value("applicant_address"),
            "ఉత్పత్తి లేదా సేవ: " + value("product_service"),
            "సంబంధిత తేదీ: " + (fields.get("date", "").strip() or "[ఐచ్ఛికం]"),
            "",
            "ఏం జరిగింది:",
            value("issue_summary"),
            "",
            "కోరుతున్న స్పందన:",
            value("desired_response"),
            "",
            "జోడింపులు: " + (fields.get("attachments", "").strip() or "[ఐచ్ఛికం]"),
        ]
    sections.extend(("", *template.warnings[language]))
    sections.append(
        "Information, not legal advice." if language == "en" else "ఇది న్యాయ సలహా కాదు; సాధారణ సమాచారం మాత్రమే."
    )
    return "\n".join(sections)
