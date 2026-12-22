"""Global 35-subject taxonomy (26 core + 9 incorporated domains) plus dynamic custom topics."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SubjectDefinition:
    """Definition of a built-in global curriculum subject."""

    slug: str
    name: str
    subtopics: tuple[str, ...]
    is_core_26: bool
    aliases: tuple[str, ...] = ()
    description: str = ""


@dataclass(frozen=True)
class ResolvedTopic:
    """Resolved subject/subtopic pair, supporting built-in and arbitrary world topics."""

    slug: str
    display_name: str
    subtopic: str
    is_custom: bool
    is_core_26: bool
    custom_topic: str | None = None
    available_subtopics: tuple[str, ...] = ()


CORE_26_SUBJECTS: tuple[SubjectDefinition, ...] = (
    SubjectDefinition(
        slug="mathematics",
        name="Mathematics",
        subtopics=("Arithmetic", "Algebra", "Geometry", "Calculus", "Statistics"),
        is_core_26=True,
        aliases=("math", "maths", "quantitative", "numeracy"),
        description="Foundational arithmetic through doctoral calculus, algebra, geometry, and statistics.",
    ),
    SubjectDefinition(
        slug="english_language_arts",
        name="English / Language Arts",
        subtopics=("Reading", "Writing", "Literature", "Grammar", "Composition"),
        is_core_26=True,
        aliases=("english", "ela", "language arts", "english literature"),
        description="Reading comprehension, rhetoric, grammar, literary analysis, and composition.",
    ),
    SubjectDefinition(
        slug="science",
        name="Science",
        subtopics=("Biology", "Chemistry", "Physics", "Earth Science", "Environmental Science"),
        is_core_26=True,
        aliases=("natural science", "natural sciences", "stem science", "biology", "chemistry", "physics"),
        description="Core empirical sciences covering life, chemical, physical, earth, and environmental systems.",
    ),
    SubjectDefinition(
        slug="history_social_studies",
        name="History / Social Studies",
        subtopics=("World History", "Civics", "Political Science", "Economics", "Sociology"),
        is_core_26=True,
        aliases=("history", "social studies", "world history", "civics", "political science"),
        description="Global historical eras (1701-2027), civic institutions, political systems, economics, and society.",
    ),
    SubjectDefinition(
        slug="geography",
        name="Geography",
        subtopics=("Physical Geography", "Human Geography", "Cartography"),
        is_core_26=True,
        aliases=("geo", "world geography", "cartography"),
        description="Landforms, climates, population dynamics, geopolitics, and spatial mapping.",
    ),
    SubjectDefinition(
        slug="art",
        name="Art",
        subtopics=("Painting", "Drawing", "Sculpture", "Photography", "Design"),
        is_core_26=True,
        aliases=("fine art", "visual art", "visual arts", "art history"),
        description="Visual arts traditions, movements, techniques, photography, and studio design.",
    ),
    SubjectDefinition(
        slug="music",
        name="Music",
        subtopics=("Instrumental", "Vocal", "Music Theory", "Composition"),
        is_core_26=True,
        aliases=("musicology", "music theory"),
        description="Instrumental and vocal craft, harmonic theory, counterpoint, and global musical traditions.",
    ),
    SubjectDefinition(
        slug="drama_theatre",
        name="Drama / Theatre",
        subtopics=("Acting", "Stagecraft", "Performance"),
        is_core_26=True,
        aliases=("drama", "theatre", "theater", "performing arts"),
        description="Dramaturgy, acting methodology, stagecraft, directing, and theatrical performance.",
    ),
    SubjectDefinition(
        slug="dance",
        name="Dance",
        subtopics=("Ballet", "Modern", "Cultural Dance"),
        is_core_26=True,
        aliases=("choreography", "ballet", "cultural dance"),
        description="Classical ballet, modern choreography, somatic technique, and global cultural dance forms.",
    ),
    SubjectDefinition(
        slug="creative_writing",
        name="Creative Writing",
        subtopics=("Poetry", "Short Stories", "Playwriting"),
        is_core_26=True,
        aliases=("poetry", "fiction writing", "playwriting"),
        description="Poetic meter and imagery, short fiction craft, dramatic dialogue, and narrative structure.",
    ),
    SubjectDefinition(
        slug="physical_education",
        name="Physical Education (P.E.)",
        subtopics=("Sports", "Fitness", "Swimming", "Gymnastics"),
        is_core_26=True,
        aliases=("pe", "p.e.", "physical education", "sports science", "athletics"),
        description="Athletic rules, exercise physiology, aquatic safety, fitness programming, and gymnastics.",
    ),
    SubjectDefinition(
        slug="health_education",
        name="Health Education",
        subtopics=("Nutrition", "First Aid", "Personal Health"),
        is_core_26=True,
        aliases=("health", "wellness", "nutrition", "first aid"),
        description="Evidence-based nutrition, emergency first aid, preventive hygiene, and mental/personal health.",
    ),
    SubjectDefinition(
        slug="foreign_languages",
        name="Foreign Languages",
        subtopics=("French", "Spanish", "German", "Chinese", "Latin", "Greek"),
        is_core_26=True,
        aliases=("languages", "modern languages", "classical languages", "french", "spanish", "german", "chinese", "latin", "greek"),
        description="World and classical language vocabulary, syntax, translation, and cultural fluency.",
    ),
    SubjectDefinition(
        slug="linguistics",
        name="Linguistics / Language Studies",
        subtopics=("Grammar", "Phonetics", "Literature"),
        is_core_26=True,
        aliases=("language studies", "phonetics", "syntax", "semantics"),
        description="Morphosyntax, articulatory and acoustic phonetics, pragmatics, and comparative philology.",
    ),
    SubjectDefinition(
        slug="computer_science_it",
        name="Computer Science / IT",
        subtopics=("Programming", "Web Development", "Robotics"),
        is_core_26=True,
        aliases=("cs", "computer science", "it", "information technology", "computing", "software engineering"),
        description="Algorithms, software architecture, web systems, embedded control, and autonomous robotics.",
    ),
    SubjectDefinition(
        slug="business_economics",
        name="Business and Economics",
        subtopics=("Accounting", "Marketing", "Entrepreneurship"),
        is_core_26=True,
        aliases=("business", "commerce", "accounting", "marketing", "entrepreneurship", "economics"),
        description="Financial accounting, consumer marketing, venture formation, and macroeconomic principles.",
    ),
    SubjectDefinition(
        slug="journalism_media",
        name="Journalism / Media Studies",
        subtopics=("Reporting", "Editing", "Media Production"),
        is_core_26=True,
        aliases=("journalism", "media studies", "mass communication", "broadcasting"),
        description="Investigative reporting, editorial ethics, digital production, and media literacy.",
    ),
    SubjectDefinition(
        slug="architecture_design",
        name="Architecture / Design",
        subtopics=("Drafting", "CAD", "Interior Design"),
        is_core_26=True,
        aliases=("architecture", "interior design", "cad", "urban design"),
        description="Architectural drafting, parametric CAD workflows, structural aesthetics, and interior spatial planning.",
    ),
    SubjectDefinition(
        slug="psychology",
        name="Psychology",
        subtopics=("Human Behavior", "Cognitive Science"),
        is_core_26=True,
        aliases=("psych", "cognitive science", "behavioral science"),
        description="Behavioral conditioning, perception, memory, neurocognition, and developmental psychology.",
    ),
    SubjectDefinition(
        slug="sociology",
        name="Sociology",
        subtopics=("Society", "Culture", "Social Structures"),
        is_core_26=True,
        aliases=("social theory", "demography"),
        description="Social stratification, institutions, cultural norms, urbanization, and sociological methods.",
    ),
    SubjectDefinition(
        slug="anthropology",
        name="Anthropology",
        subtopics=("Human Evolution", "Cultural Studies"),
        is_core_26=True,
        aliases=("anthro", "ethnography", "archaeology"),
        description="Paleoanthropology, human biological adaptation, ethnographic fieldwork, and comparative culture.",
    ),
    SubjectDefinition(
        slug="philosophy",
        name="Philosophy",
        subtopics=("Ethics", "Logic", "Critical Thinking"),
        is_core_26=True,
        aliases=("logic", "epistemology", "critical thinking"),
        description="Formal and informal logic, normative ethics, epistemology, metaphysics, and critical reasoning.",
    ),
    SubjectDefinition(
        slug="environmental_studies",
        name="Environmental Studies",
        subtopics=("Ecology", "Sustainability"),
        is_core_26=True,
        aliases=("ecology", "sustainability", "climate studies"),
        description="Ecosystem dynamics, biodiversity conservation, circular sustainability, and climate policy.",
    ),
    SubjectDefinition(
        slug="astronomy",
        name="Astronomy",
        subtopics=("Space Science", "Cosmology"),
        is_core_26=True,
        aliases=("astrophysics", "cosmology", "space science"),
        description="Planetary dynamics, observational astronomy, exoplanets, cosmology, and 2027 space/eclipse events.",
    ),
    SubjectDefinition(
        slug="home_economics",
        name="Home Economics / Life Skills",
        subtopics=("Cooking", "Budgeting", "Family Studies"),
        is_core_26=True,
        aliases=("life skills", "family consumer science", "personal finance", "culinary"),
        description="Culinary food safety, household budgeting, consumer decision-making, and family studies.",
    ),
    SubjectDefinition(
        slug="religious_studies_ethics",
        name="Religious Studies / Ethics",
        subtopics=("Comparative Religion", "Moral Philosophy"),
        is_core_26=True,
        aliases=("religion", "theology", "comparative religion", "moral philosophy"),
        description="Comparative world religions, sacred traditions, interfaith history, and moral philosophy.",
    ),
)

EXPANSION_9_SUBJECTS: tuple[SubjectDefinition, ...] = (
    SubjectDefinition(
        slug="early_childhood_foundations",
        name="Early Childhood Foundations",
        subtopics=(
            "Phonics",
            "Early Numeracy",
            "Shapes and Colors",
            "Sensory Discovery",
            "Social-Emotional Learning",
        ),
        is_core_26=False,
        aliases=("early childhood", "preschool", "nursery foundations", "phonics"),
        description="Age-appropriate foundational literacy, counting, shapes, colors, and world awareness for Nursery-Grade 2.",
    ),
    SubjectDefinition(
        slug="engineering_applied_tech",
        name="Engineering & Applied Technology",
        subtopics=(
            "Mechanical Engineering",
            "Electrical Engineering",
            "Civil Engineering",
            "Chemical Engineering",
            "Aerospace",
            "Semiconductors",
            "Renewable Energy",
        ),
        is_core_26=False,
        aliases=("engineering", "applied technology", "mechanical", "electrical", "civil", "aerospace"),
        description="Core engineering disciplines from 18th-century steam mechanics to 2027 clean-energy and semiconductor systems.",
    ),
    SubjectDefinition(
        slug="ai_data_cybersecurity",
        name="Artificial Intelligence, Data Science & Cybersecurity",
        subtopics=(
            "Machine Learning",
            "Generative AI & Agents",
            "Data Engineering",
            "Cryptography",
            "Network Security",
            "Quantum Computing",
        ),
        is_core_26=False,
        aliases=("ai", "artificial intelligence", "data science", "cybersecurity", "machine learning"),
        description="Statistical learning, agentic AI architectures through 2027, post-quantum cryptography, and security engineering.",
    ),
    SubjectDefinition(
        slug="medicine_health_sciences",
        name="Medicine, Nursing & Allied Health Sciences",
        subtopics=(
            "Anatomy",
            "Physiology",
            "Pharmacology",
            "Pathology",
            "Epidemiology",
            "Public Health",
            "Bioethics",
        ),
        is_core_26=False,
        aliases=("medicine", "medical", "nursing", "pharmacology", "epidemiology", "public health"),
        description="Pre-clinical and clinical medical sciences, nursing care, global epidemiology, and bioethical frameworks.",
    ),
    SubjectDefinition(
        slug="law_governance_ir",
        name="Law, Governance & International Relations",
        subtopics=(
            "Constitutional Law",
            "Corporate & IP Law",
            "International Treaties",
            "Human Rights",
            "Diplomacy",
        ),
        is_core_26=False,
        aliases=("law", "jurisprudence", "international relations", "governance", "legal studies"),
        description="Comparative legal traditions, constitutionalism, international treaties (1701-2027), and diplomatic governance.",
    ),
    SubjectDefinition(
        slug="finance_mba_strategy",
        name="Finance, MBA & Executive Strategy",
        subtopics=(
            "Corporate Finance",
            "Econometrics",
            "FinTech",
            "Supply Chain & Operations",
            "Organizational Leadership",
            "Venture Capital",
        ),
        is_core_26=False,
        aliases=("finance", "mba", "strategy", "corporate finance", "supply chain", "fintech"),
        description="Capital allocation, valuation, econometric modeling, global operations, and C-suite strategic management.",
    ),
    SubjectDefinition(
        slug="agriculture_veterinary",
        name="Agriculture, Food Science & Veterinary Studies",
        subtopics=(
            "Agronomy",
            "Precision Agriculture",
            "Biotechnology",
            "Animal Science",
            "Global Food Security",
        ),
        is_core_26=False,
        aliases=("agriculture", "agronomy", "veterinary", "food science"),
        description="Sustainable crop systems, agricultural biotechnology, livestock health, and global food supply resilience.",
    ),
    SubjectDefinition(
        slug="world_regional_languages",
        name="Extended World & Regional Languages",
        subtopics=(
            "Arabic",
            "Hindi",
            "Bengali",
            "Urdu",
            "Japanese",
            "Korean",
            "Portuguese",
            "Russian",
            "Swahili",
            "Sanskrit",
        ),
        is_core_26=False,
        aliases=("regional languages", "world languages", "arabic", "hindi", "bengali", "japanese", "korean", "urdu"),
        description="Global linguistic diversity beyond European classics, spanning Asian, African, Middle Eastern, and Slavic scripts.",
    ),
    SubjectDefinition(
        slug="global_knowledge_milestones",
        name="Global General Knowledge & Milestones (1701–2027)",
        subtopics=(
            "Scientific & Industrial Revolutions",
            "Geopolitics",
            "Global Prizes",
            "World Sports",
            "Space Missions",
            "Climate Accords",
        ),
        is_core_26=False,
        aliases=("general knowledge", "gk", "current affairs", "global milestones", "trivia"),
        description="Cross-disciplinary world milestones from the 18th-century Enlightenment through confirmed 2027 global events.",
    ),
)

ALL_SUBJECTS: tuple[SubjectDefinition, ...] = CORE_26_SUBJECTS + EXPANSION_9_SUBJECTS


def _normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()


_SUBJECT_LOOKUP: dict[str, SubjectDefinition] = {}
for _subj in ALL_SUBJECTS:
    _SUBJECT_LOOKUP[_normalize_key(_subj.slug)] = _subj
    _SUBJECT_LOOKUP[_normalize_key(_subj.name)] = _subj
    for _alias in _subj.aliases:
        _SUBJECT_LOOKUP[_normalize_key(_alias)] = _subj


def resolve_subject(
    subject_input: str,
    subtopic: str | None = None,
    custom_topic: str | None = None,
) -> ResolvedTopic:
    """Resolve a built-in subject (by slug, name, or alias) or create a dynamic global custom topic."""
    cleaned = subject_input.strip()
    if not cleaned:
        raise ValueError("subject must be a non-empty string")

    key = _normalize_key(cleaned)
    matched = _SUBJECT_LOOKUP.get(key)

    if matched is not None:
        resolved_subtopic = matched.subtopics[0]
        if subtopic and subtopic.strip():
            req_sub_norm = _normalize_key(subtopic)
            found_sub = next(
                (st for st in matched.subtopics if _normalize_key(st) == req_sub_norm),
                None,
            )
            resolved_subtopic = found_sub if found_sub is not None else subtopic.strip()
        elif key in {_normalize_key(st) for st in matched.subtopics}:
            resolved_subtopic = next(
                st for st in matched.subtopics if _normalize_key(st) == key
            )

        return ResolvedTopic(
            slug=matched.slug,
            display_name=matched.name,
            subtopic=resolved_subtopic,
            is_custom=False,
            is_core_26=matched.is_core_26,
            custom_topic=custom_topic.strip() if custom_topic and custom_topic.strip() else None,
            available_subtopics=tuple(matched.subtopics),
        )

    resolved_sub = (
        subtopic.strip()
        if subtopic and subtopic.strip()
        else (custom_topic.strip() if custom_topic and custom_topic.strip() else "General")
    )
    return ResolvedTopic(
        slug="custom",
        display_name=cleaned,
        subtopic=resolved_sub,
        is_custom=True,
        is_core_26=False,
        custom_topic=custom_topic.strip() if custom_topic and custom_topic.strip() else cleaned,
        available_subtopics=(resolved_sub,),
    )
