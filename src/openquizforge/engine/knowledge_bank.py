"""Curated multi-era (1701-2027) domain knowledge engine for all 35 global subjects and custom topics."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from openquizforge.engine.validator import compute_content_hash
from openquizforge.models.schemas import (
    EpistemicStatus,
    OptionItem,
    QuestionItem,
    QuestionType,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES, DifficultyLevel
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES, EducationLevel
from openquizforge.taxonomy.subjects import ResolvedTopic
from openquizforge.taxonomy.temporal import TemporalContext, classify_epistemic_status


@dataclass(frozen=True)
class DomainFact:
    """Structured pedagogical fact anchor used for offline zero-key question synthesis."""

    concept: str
    correct: str
    distractors: tuple[tuple[str, str], tuple[str, str], tuple[str, str]]
    explanation: str
    focus_year: int
    is_scheduled_2027: bool = False


# Authentic multi-era (1701-2027) anchors covering all 35 built-in domains
DOMAIN_FACTS: dict[str, list[DomainFact]] = {
    "mathematics": [
        DomainFact(
            concept="Euler's identity linking exponential and trigonometric functions",
            correct="e^(i*pi) + 1 = 0",
            distractors=(
                ("e^(i*pi) - 1 = 0", "Sign error on cos(pi) = -1."),
                ("e^(pi) + i = 0", "Confused real exponent with imaginary rotation."),
                ("sin(pi) + e^i = 1", "Confused real and imaginary components."),
            ),
            explanation="Published in Leonhard Euler's 1748 Introductio, setting x = pi in e^(ix) = cos(x) + i*sin(x) yields e^(i*pi) = -1.",
            focus_year=1748,
        ),
        DomainFact(
            concept="Bayes' theorem for updating conditional probability",
            correct="P(A|B) = [P(B|A) * P(A)] / P(B)",
            distractors=(
                ("P(A|B) = P(A) + P(B)", "Added marginal probabilities instead of conditioning."),
                ("P(A|B) = P(B|A) * P(B)", "Omitted the prior and reversed the denominator."),
                ("P(A|B) = P(A) / P(B|A)", "Inverted the likelihood term."),
            ),
            explanation="Thomas Bayes' 1763 essay formalized posterior probability as likelihood times prior divided by marginal evidence.",
            focus_year=1763,
        ),
    ],
    "english_language_arts": [
        DomainFact(
            concept="distinguishing active voice from passive voice in formal prose",
            correct="The subject performs the action directly in active voice rather than receiving it",
            distractors=(
                ("Passive voice is defined strictly by using past-tense verbs", "Confuses grammatical tense with voice."),
                ("Active voice forbids auxiliary verbs in every sentence", "Overgeneralizes tense auxiliaries."),
                ("Passive voice removes the main verb from the predicate", "Passive uses 'be' plus a past participle."),
            ),
            explanation="Grammatical voice tracks agency: active clauses place the agent as subject, while passive clauses promote the patient to subject.",
            focus_year=1762,
        ),
        DomainFact(
            concept="dramatic irony as a narrative device in modern and classical literature",
            correct="The audience knows crucial information that characters within the narrative do not",
            distractors=(
                ("A character exaggerates for comic hyperbole", "Describes hyperbole, not dramatic irony."),
                ("Two words share identical ending vowel-consonant sounds", "Describes rhyme."),
                ("The narrator shifts unexpectedly from prose to sonnet meter", "Describes formal shift, not irony."),
            ),
            explanation="Dramatic irony generates tension by creating an epistemic gap between audience awareness and character belief.",
            focus_year=1813,
        ),
    ],
    "science": [
        DomainFact(
            concept="conservation of mass in closed chemical reactions (Antoine Lavoisier)",
            correct="Total mass of reactants equals total mass of products in a closed system",
            distractors=(
                ("Mass is destroyed whenever combustion releases heat", "Phlogiston-era misconception disproved by Lavoisier."),
                ("Gas-forming reactions always lose half their atomic mass", "Ignores gaseous products in an open vessel."),
                ("Catalysts increase product mass by permanently bonding into products", "Catalysts are regenerated unchanged."),
            ),
            explanation="Lavoisier's 1789 Traité Élémentaire de Chimie established mass conservation by measuring sealed combustion vessels.",
            focus_year=1789,
        ),
        DomainFact(
            concept="cellular ATP synthesis through oxidative phosphorylation",
            correct="A proton gradient across the inner mitochondrial membrane drives ATP synthase",
            distractors=(
                ("Ribosomes directly convert glucose into ATP without oxygen", "Ribosomes synthesize proteins."),
                ("DNA helicase splits water molecules inside the nucleus", "Confuses replication with photosynthesis."),
                ("Osmosis across the cell wall generates heat that fuses ADP", "Misidentifies chemiosmosis."),
            ),
            explanation="Peter Mitchell's chemiosmotic theory explains how the electron transport chain pumps protons to power ATP synthase.",
            focus_year=1961,
        ),
    ],
    "history_social_studies": [
        DomainFact(
            concept="separation of powers articulated in Montesquieu's 18th-century political philosophy",
            correct="Dividing governmental authority across legislative, executive, and judicial branches prevents tyranny",
            distractors=(
                ("Concentrating judicial and legislative authority in a single monarch", "Describes absolutism, the opposite of Montesquieu's thesis."),
                ("Abolishing written constitutions in favor of mercantile guilds", "Confuses guild economics with constitutional design."),
                ("Replacing courts with direct military tribunals during peacetime", "Contradicts independent judiciary safeguards."),
            ),
            explanation="Montesquieu's The Spirit of the Laws (1748) shaped modern constitutional checks and balances worldwide.",
            focus_year=1748,
        ),
        DomainFact(
            concept="impact of the 18th-century Watt steam engine on global industrialization",
            correct="Adding a separate condenser dramatically raised thermal efficiency and enabled factory mechanization",
            distractors=(
                ("Eliminating coal entirely in favor of solar mirrors", "Steam engines relied heavily on coal combustion."),
                ("Restricting textile production to seasonal river currents", "Steam freed factories from river locations."),
                ("Ending maritime trade between Europe and Asia", "Steam power later accelerated global shipping."),
            ),
            explanation="James Watt's 1769 separate-condenser patent multiplied efficiency over Newcomen engines, catalyzing the Industrial Revolution.",
            focus_year=1769,
        ),
    ],
    "geography": [
        DomainFact(
            concept="distortion trade-offs in the Mercator cylindrical map projection",
            correct="It preserves local angles and compass bearings (conformal) while inflating high-latitude landmass area",
            distractors=(
                ("It preserves exact land area everywhere from equator to poles", "Describes equal-area projections like Gall-Peters."),
                ("It eliminates longitude lines north of 60 degrees", "Meridians remain parallel vertical lines."),
                ("It cannot represent oceanic navigation rhumb lines", "Straight rhumb lines are its defining navigational strength."),
            ),
            explanation="Conformal cylindrical projections stretch poleward scale, making Greenland appear comparable to Africa despite being far smaller.",
            focus_year=1884,
        ),
        DomainFact(
            concept="plate tectonic drivers of deep oceanic trenches and volcanic arcs",
            correct="Subduction of denser oceanic lithosphere beneath lighter crust at convergent boundaries",
            distractors=(
                ("Horizontal sliding along transform faults without vertical sinking", "Transform margins lack deep subduction trenches."),
                ("Tidal pull of the Moon lifting seafloor basalt upward", "Tides do not drive lithospheric subduction."),
                ("River sediment compaction near passive continental shelves", "Passive margins lack active subduction arcs."),
            ),
            explanation="Convergent subduction zones recycle dense oceanic crust into the mantle, generating trenches like the Mariana Trench.",
            focus_year=1968,
        ),
    ],
    "art": [
        DomainFact(
            concept="Impressionist brushwork and optical color mixing in 19th-century painting",
            correct="Short broken strokes of unmixed color placed side by side to capture fleeting natural light",
            distractors=(
                ("Smooth invisible glazing restricted strictly to monochrome sepia", "Describes traditional academic chiaroscuro glazing."),
                ("Exclusive use of geometric cubes depicting multiple viewpoints simultaneously", "Describes Analytical Cubism."),
                ("Thick concrete relief casting without pigments", "Describes architectural relief rather than Impressionism."),
            ),
            explanation="Starting with the 1874 Paris exhibition, Impressionists painted en plein air to record transient light and atmospheric color.",
            focus_year=1874,
        ),
    ],
    "music": [
        DomainFact(
            concept="harmonic resolution of a dominant seventh chord (V7) to the tonic (I)",
            correct="The leading tone resolves upward by half-step to the tonic while the chordal seventh resolves downward by step",
            distractors=(
                ("Every voice leaps upward by an octave simultaneously", "Creates parallel octaves and ignores voice-leading tendencies."),
                ("The tonic note is omitted so the cadence remains suspended", "Describes deceptive or half cadences."),
                ("All intervals invert into parallel fifths", "Parallel fifths violate common-practice counterpoint."),
            ),
            explanation="Common-practice voice leading resolves the tritone inside V7 cleanly to the stable root and third of the tonic triad.",
            focus_year=1722,
        ),
    ],
    "drama_theatre": [
        DomainFact(
            concept="Konstantin Stanislavski's system for realistic acting preparation",
            correct="Building truthful performance from character objectives, given circumstances, and emotional memory",
            distractors=(
                ("Declaming lines in rigid static poses facing only the audience", "Describes stylized 18th-century declamation."),
                ("Eliminating scripts entirely in favor of silent acrobatics", "Describes pure mime/acrobatics."),
                ("Wearing fixed wooden masks to prevent facial expression", "Describes masked classical traditions rather than psychological realism."),
            ),
            explanation="Developed at the Moscow Art Theatre, Stanislavski's methodology anchored modern psychological realism in theatre and film.",
            focus_year=1898,
        ),
    ],
    "dance": [
        DomainFact(
            concept="core contrast between classical ballet alignment and Martha Graham's modern dance technique",
            correct="Modern dance embraced grounded weight, floor work, and torso contraction-release rather than ethereal turnout alone",
            distractors=(
                ("Modern dance prohibited bare feet and required pointe shoes", "Modern dance famously used bare feet and natural weight."),
                ("Classical ballet rejected musical phrasing and structured positions", "Classical ballet is codified around five turnout positions."),
                ("Both traditions forbid asymmetric movement of the spine", "Modern choreography centers on expressive spinal articulation."),
            ),
            explanation="Early 20th-century pioneers like Martha Graham built a grounded, breath-driven movement vocabulary contrasting with classical ballet.",
            focus_year=1926,
        ),
    ],
    "creative_writing": [
        DomainFact(
            concept="structural turn (volta) in classical and modern sonnet composition",
            correct="A rhetorical or emotional pivot that reframes, complicates, or resolves the poem's opening proposition",
            distractors=(
                ("The mandatory repetition of the exact first line fourteen times", "Confuses volta with refrain."),
                ("Switching from verse into an index of character biographies", "Unrelated to poetic form."),
                ("Removing all imagery and figurative metaphors", "Sonnets rely heavily on concentrated imagery."),
            ),
            explanation="Whether placed at line 9 (Petrarchan) or before the closing couplet (Shakespearean), the volta drives poetic discovery.",
            focus_year=1807,
        ),
    ],
    "physical_education": [
        DomainFact(
            concept="principle of progressive overload in evidence-based athletic fitness training",
            correct="Gradually increasing training volume, intensity, or complexity so physiological systems adapt safely",
            distractors=(
                ("Performing identical low-effort exercises indefinitely without adjustment", "Leads to a training plateau rather than adaptation."),
                ("Eliminating rest days completely so muscles never recover", "Causes overtraining syndrome and injury."),
                ("Doubling maximum load every single training session", "Unsafe spike violating gradual progression."),
            ),
            explanation="Controlled incremental stress followed by recovery triggers muscular, neuromuscular, and cardiorespiratory adaptation.",
            focus_year=1945,
        ),
    ],
    "health_education": [
        DomainFact(
            concept="primary emergency first-aid priority for an unresponsive adult who is not breathing normally",
            correct="Ensure scene safety, call emergency services, begin high-quality chest compressions (CPR), and apply an AED ASAP",
            distractors=(
                ("Give the person water immediately to restore consciousness", "Dangerous aspiration hazard in an unresponsive patient."),
                ("Wait 15 minutes to see if breathing resumes spontaneously", "Irreversible brain hypoxia begins within minutes."),
                ("Place the person upright in a chair without calling for help", "Delays perfusion and defibrillation."),
            ),
            explanation="Early CPR and rapid automated external defibrillation preserve cerebral and coronary perfusion during cardiac arrest.",
            focus_year=2025,
        ),
    ],
    "foreign_languages": [
        DomainFact(
            concept="grammatical gender and case inflection across Indo-European languages (French, Spanish, German, Latin, Greek)",
            correct="Determiners and adjectives agree morphologically with the grammatical gender, number, and (where present) case of the noun",
            distractors=(
                ("Grammatical gender always matches biological sex with zero exceptions", "Inanimate objects routinely carry masculine, feminine, or neuter gender."),
                ("Latin and Ancient Greek rely solely on strict word order with no noun cases", "Both are heavily inflected case languages."),
                ("Mandarin Chinese conjugates verbs across six person-number endings", "Mandarin is analytic and marks aspect via particles rather than person endings."),
            ),
            explanation="Understanding inflectional agreement versus analytic structure (such as Chinese 中文 aspect particles) is foundational in comparative language study.",
            focus_year=1786,
        ),
    ],
    "linguistics": [
        DomainFact(
            concept="distinction between a phoneme and an allophone in phonological analysis",
            correct="Phonemes distinguish word meaning in a language whereas allophones are predictable contextual realizations of one phoneme",
            distractors=(
                ("Allophones are always written with completely separate alphabet letters", "Orthography rarely marks sub-phonemic allophones."),
                ("Phonemes exist only in spoken poetry and not in everyday speech", "Every spoken language organizes sounds into phonemes."),
                ("Substituting an allophone always reverses the dictionary meaning of a word", "Minimal-pair contrast defines distinct phonemes."),
            ),
            explanation="For example, aspirated [pʰ] in English 'pin' and unaspirated [p] in 'spin' are allophones of the single phoneme /p/.",
            focus_year=1939,
        ),
    ],
    "computer_science_it": [
        DomainFact(
            concept="asymptotic time complexity of binary search on a sorted array of n elements",
            correct="O(log n) because each comparison halves the remaining search interval",
            distractors=(
                ("O(n^2) due to nested pairwise swaps", "Describes quadratic sorting algorithms like bubble sort."),
                ("O(1) regardless of whether the target is at an arbitrary index", "Constant worst-case lookup requires hashing, not comparison search."),
                ("O(n log n) because it re-sorts the array on every step", "Assumes the input array is already sorted."),
            ),
            explanation="Eliminating half of the candidate range per iteration yields at most floor(log2(n)) + 1 comparisons.",
            focus_year=1946,
        ),
    ],
    "business_economics": [
        DomainFact(
            concept="fundamental double-entry accounting equation",
            correct="Assets = Liabilities + Owners' Equity",
            distractors=(
                ("Assets + Liabilities = Revenue", "Conflates balance-sheet accounts with income-statement flows."),
                ("Equity = Assets + Liabilities", "Reverses the sign of liabilities."),
                ("Cash Flow = Fixed Assets - Inventory", "Confuses cash-flow statement with working-capital items."),
            ),
            explanation="Every balanced accounting transaction preserves the identity Assets = Liabilities + Equity across the balance sheet.",
            focus_year=1776,
        ),
    ],
    "journalism_media": [
        DomainFact(
            concept="inverted pyramid structure in hard-news reporting and editing",
            correct="Presenting the most essential facts (who, what, when, where, why) first, followed by supporting details in descending priority",
            distractors=(
                ("Hiding the main event until the final paragraph for suspense", "Describes dramatic fiction pacing, not hard news."),
                ("Omitting source attribution to save column space", "Attribution is essential for journalistic verification."),
                ("Replacing factual verification with anonymous social speculation", "Violates core newsroom verification ethics."),
            ),
            explanation="Adopted widely during 19th-century telegraph journalism, the inverted pyramid ensures readers and editors get critical facts immediately.",
            focus_year=1865,
        ),
    ],
    "architecture_design": [
        DomainFact(
            concept="role of orthographic projection in architectural drafting and CAD",
            correct="Representing three-dimensional structures in true-to-scale 2D plans, elevations, and sections without perspective foreshortening",
            distractors=(
                ("Distorting parallel lines toward vanishing points to measure exact beam lengths", "Describes perspective drawing, which cannot be scaled directly."),
                ("Replacing structural dimensions with decorative color swatches only", "Construction drafting requires exact dimensional tolerances."),
                ("Preventing CAD models from generating floor-plan cross sections", "Modern BIM/CAD automates orthographic section extraction."),
            ),
            explanation="Orthographic projections preserve exact linear dimensions across plan, elevation, and section sheets for fabrication and building codes.",
            focus_year=1799,
        ),
    ],
    "psychology": [
        DomainFact(
            concept="distinction between classical conditioning and operant conditioning",
            correct="Classical conditioning pairs involuntary reflexes with neutral stimuli, while operant conditioning shapes voluntary behavior via consequences",
            distractors=(
                ("Operant conditioning applies exclusively to genetic reflexes present at birth", "Operant learning modifies voluntary emitted behaviors."),
                ("Classical conditioning relies strictly on financial rewards", "Confuses stimulus-stimulus pairing with secondary reinforcers."),
                ("Neither paradigm can be tested empirically under controlled conditions", "Both form pillars of experimental behavioral science."),
            ),
            explanation="Pavlov demonstrated stimulus-response association while Skinner formalized reinforcement and punishment schedules for voluntary actions.",
            focus_year=1938,
        ),
    ],
    "sociology": [
        DomainFact(
            concept="Émile Durkheim's concept of social facts and anomie",
            correct="Social norms and institutions exert external coercive power over individuals, and rapid norm breakdown creates anomie",
            distractors=(
                ("All social outcomes are reducible solely to isolated individual genetics", "Durkheim argued society is a reality sui generis."),
                ("Anomie describes total consensus and zero social change", "Anomie denotes normlessness and weakened social regulation."),
                ("Sociological inquiry rejects statistical analysis of population trends", "Durkheim pioneered quantitative sociological statistics."),
            ),
            explanation="Durkheim's late-19th-century works established sociology as an empirical discipline studying collective structures.",
            focus_year=1897,
        ),
    ],
    "anthropology": [
        DomainFact(
            concept="participant observation as a foundational method in cultural anthropology",
            correct="Long-term immersive fieldwork balancing emic insider understanding with etic analytical observation",
            distractors=(
                ("Analyzing cultures exclusively from distant colonial travel diaries", "Describes armchair anthropology rejected by modern fieldwork."),
                ("Imposing the researcher's own cultural morality to rank societies as superior", "Describes ethnocentrism rather than cultural relativism."),
                ("Limiting anthropology strictly to laboratory DNA sequencing without ethnography", "Confuses biological genetics with cultural ethnography."),
            ),
            explanation="Pioneered in early 20th-century ethnography, participant observation grounds cross-cultural research in lived context.",
            focus_year=1922,
        ),
    ],
    "philosophy": [
        DomainFact(
            concept="logical validity versus soundness in deductive reasoning",
            correct="An argument is valid if true premises guarantee a true conclusion, and sound only if it is both valid and has actually true premises",
            distractors=(
                ("Every valid argument automatically contains exclusively true premises", "A valid argument can still have false premises."),
                ("Soundness depends solely on persuasive rhetoric rather than truth", "Confuses logic with rhetorical appeal."),
                ("Invalid arguments become valid whenever their conclusion happens to be true", "Truth of a conclusion alone does not confer deductive validity."),
            ),
            explanation="Separating formal structural validity from factual premise truth is the cornerstone of logic and critical thinking.",
            focus_year=1781,
        ),
    ],
    "environmental_studies": [
        DomainFact(
            concept="trophic cascade effects within ecological food webs",
            correct="Adding or removing an apex predator indirectly alters population density and biomass across multiple lower trophic levels",
            distractors=(
                ("Energy transfer between trophic levels is 100% efficient with zero heat loss", "Violates the ~10% ecological transfer efficiency rule."),
                ("Removing predators permanently eliminates primary producers from photosynthesis", "Overgrazing may reduce plants, not halt photosynthesis physics."),
                ("Abiotic climate variables have no interaction with living ecosystems", "Ecosystems couple biotic webs with abiotic cycles."),
            ),
            explanation="Top-down predator regulation shapes herbivore behavior and vegetation recovery across terrestrial and marine ecosystems.",
            focus_year=1980,
        ),
    ],
    "astronomy": [
        DomainFact(
            concept="the August 2, 2027 total solar eclipse celestial geometry",
            correct="The Moon passes near perigee directly between Earth and Sun, producing over 6 minutes of totality across North Africa and Southern Europe",
            distractors=(
                ("Earth's shadow darkens the Sun from behind Mars", "A solar eclipse is caused by the Moon's shadow falling on Earth."),
                ("Totality will last less than 15 seconds due to lunar apogee", "Near-perigee lunar proximity makes the 2027 eclipse unusually long."),
                ("The eclipse is caused by Jupiter transiting inside Earth's orbit", "Jupiter orbits beyond Mars and never passes between Earth and Sun."),
            ),
            explanation="Confirmed by ephemeris orbital mechanics, the August 2, 2027 total solar eclipse offers up to ~6m 22s of totality near Luxor, Egypt.",
            focus_year=2027,
            is_scheduled_2027=True,
        ),
        DomainFact(
            concept="observational evidence for cosmic expansion (Hubble-Lemaître Law)",
            correct="Distant galaxies exhibit systematic cosmological redshift proportional to their proper distance",
            distractors=(
                ("All galaxies orbit a single stationary star at the edge of the Milky Way", "Space expands isotropically with no privileged center."),
                ("Light from distant galaxies always shifts toward higher-frequency gamma rays", "Expansion stretches wavelengths toward the red end."),
                ("Gravity repels planets inside our Solar System at superluminal speed", "Bound local systems like galaxies and planetary orbits do not expand."),
            ),
            explanation="Independent redshift-distance measurements by Georges Lemaître (1927) and Edwin Hubble (1929) established cosmic expansion.",
            focus_year=1929,
        ),
    ],
    "home_economics": [
        DomainFact(
            concept="zero-based household budgeting and emergency fund resilience",
            correct="Allocating every unit of net income intentionally across necessities, savings, debt repayment, and discretionary goals",
            distractors=(
                ("Spending all net income on discretionary purchases until the balance hits zero", "Misunderstands 'zero-based' as reckless spending."),
                ("Ignoring irregular annual expenses like insurance and home repairs", "Sinking funds for irregular costs are central to sound budgeting."),
                ("Relying exclusively on high-interest credit cards as an emergency reserve", "High-APR revolving debt compounds financial vulnerability."),
            ),
            explanation="Zero-based budgeting ensures income minus planned allocations equals zero, building liquid reserves before discretionary spending.",
            focus_year=2024,
        ),
    ],
    "religious_studies_ethics": [
        DomainFact(
            concept="distinction between deontological ethics and consequentialist (utilitarian) moral philosophy",
            correct="Deontology evaluates actions by moral duty and universalizable rules, whereas consequentialism judges actions primarily by their outcomes",
            distractors=(
                ("Deontology argues that lying is always virtuous whenever it maximizes short-term profit", "Kant's deontology forbids treating persons merely as means."),
                ("Utilitarianism ignores human welfare and focuses strictly on ancient ritual dress", "Utilitarianism evaluates aggregate well-being/utility."),
                ("Comparative ethics treats all moral frameworks as identical in their conclusions", "Different ethical systems often yield competing duties in dilemmas."),
            ),
            explanation="Immanuel Kant (1785) and Jeremy Bentham (1789) crystallized duty-based versus outcome-based traditions studied across global ethics.",
            focus_year=1785,
        ),
    ],
    "early_childhood_foundations": [
        DomainFact(
            concept="phonemic awareness in early reading readiness",
            correct="Hearing and blending individual letter sounds (such as /c/ - /a/ - /t/) to form spoken words",
            distractors=(
                ("Memorizing university grammar diagrams before learning letter sounds", "Inappropriate developmental sequence for early childhood."),
                ("Guessing words strictly from the color of the book cover", "Cover color carries no phonetic decoding information."),
                ("Skipping spoken sounds completely when learning to read", "Phonological decoding is the foundation of early literacy."),
            ),
            explanation="Recognizing and blending phonemes equips Nursery through Grade 2 learners to decode unfamiliar words independently.",
            focus_year=2024,
        ),
    ],
    "engineering_applied_tech": [
        DomainFact(
            concept="Ohm's Law and power dissipation in DC electrical circuits",
            correct="Current is directly proportional to voltage across an ohmic resistor (V = I*R), and power dissipated is P = V*I = I^2*R",
            distractors=(
                ("Doubling resistance at constant voltage quadruples electric current", "Current halves when resistance doubles at fixed voltage."),
                ("Electric power in a resistor is independent of current squared", "Joule heating scales with I^2*R."),
                ("Superconductors exhibit infinite resistance at cryogenic temperatures", "Superconductors exhibit zero DC electrical resistance."),
            ),
            explanation="Georg Ohm's 1827 treatise established the linear V = IR relation foundational to modern electrical and semiconductor engineering.",
            focus_year=1827,
        ),
    ],
    "ai_data_cybersecurity": [
        DomainFact(
            concept="mitigating prompt injection and tool-exfiltration risks in agentic AI systems through 2027",
            correct="Enforcing strict privilege separation, input/data untrusted boundaries, schema validation, and explicit authorization gates for sensitive tools",
            distractors=(
                ("Granting autonomous agents unrestricted root shell access to speed up prompts", "Violates least-privilege security design."),
                ("Assuming natural-language system instructions alone prevent adversarial web-page injections", "Untrusted external content can subvert purely textual guardrails."),
                ("Replacing cryptographic authentication with longer conversational greetings", "Greetings provide zero cryptographic assurance."),
            ),
            explanation="As multi-tool AI agents mature through 2026-2027, defense-in-depth architectural isolation and least-privilege controls remain mandatory.",
            focus_year=2027,
            is_scheduled_2027=False,
        ),
        DomainFact(
            concept="asymmetric public-key cryptography vs symmetric encryption",
            correct="Public-key schemes use mathematically linked public/private key pairs for key exchange and signatures, while symmetric ciphers encrypt bulk data efficiently",
            distractors=(
                ("Public-key algorithms share one identical secret password publicly with everyone", "Private keys must never be shared."),
                ("Symmetric encryption is always slower than RSA for gigabyte file transfers", "AES symmetric encryption is orders of magnitude faster."),
                ("Cryptographic hash functions can be trivially reversed to recover plaintext passwords", "Secure hashes are designed to be one-way preimage-resistant."),
            ),
            explanation="Hybrid TLS protocols pair asymmetric key establishment (evolving toward post-quantum ML-KEM) with fast symmetric AEAD ciphers.",
            focus_year=1976,
        ),
    ],
    "medicine_health_sciences": [
        DomainFact(
            concept="randomized controlled trials (RCTs) in evidence-based medicine and epidemiology",
            correct="Random allocation balances both measured and unmeasured confounders across treatment and control arms to support causal inference",
            distractors=(
                ("Assigning healthier volunteers exclusively to the experimental drug arm", "Introduces severe selection bias."),
                ("Eliminating control groups so every participant receives unblinded therapy", "Removes the counterfactual baseline needed to measure efficacy."),
                ("Publishing only favorable patient anecdotes while discarding adverse events", "Creates publication and reporting bias."),
            ),
            explanation="Modern clinical trial methodology (formalized from the 1948 MRC streptomycin trial onward) minimizes bias and confounding.",
            focus_year=1948,
        ),
    ],
    "law_governance_ir": [
        DomainFact(
            concept="principle of pacta sunt servanda in public international law and treaties",
            correct="Valid treaties in force are binding upon the signatory states and must be performed in good faith",
            distractors=(
                ("States may ignore ratified treaties whenever domestic elections occur", "Domestic law cannot unilaterally justify treaty breach under VCLT Art. 27."),
                ("Treaties apply only to private corporations and never sovereign states", "Treaties primarily bind sovereign states and international organizations."),
                ("Customary international law requires every treaty to expire after 12 months", "Treaties persist according to their own duration and termination clauses."),
            ),
            explanation="Codified in Article 26 of the 1969 Vienna Convention on the Law of Treaties, pacta sunt servanda anchors international treaty stability.",
            focus_year=1969,
        ),
    ],
    "finance_mba_strategy": [
        DomainFact(
            concept="Net Present Value (NPV) vs Internal Rate of Return (IRR) in MBA capital budgeting",
            correct="NPV directly measures absolute shareholder value creation at the firm's cost of capital and avoids multiple-IRR or scale distortions",
            distractors=(
                ("IRR always ranks mutually exclusive projects of different scales identically to NPV", "Scale differences frequently cause IRR and NPV rankings to diverge."),
                ("NPV ignores the time value of money by summing undiscounted cash flows", "NPV discounts each cash flow at the risk-adjusted WACC."),
                ("Projects with negative NPV should be accepted whenever accounting revenue rises", "Negative NPV destroys economic value relative to opportunity cost."),
            ),
            explanation="In corporate finance, positive-NPV capital allocation using risk-adjusted discount rates remains the gold standard for mutually exclusive investments.",
            focus_year=1958,
        ),
    ],
    "agriculture_veterinary": [
        DomainFact(
            concept="integrated pest management (IPM) and precision agriculture sustainability",
            correct="Combining biological controls, crop rotation, threshold monitoring, and targeted inputs to protect yields while minimizing ecological harm",
            distractors=(
                ("Applying maximum broad-spectrum pesticide doses weekly regardless of pest presence", "Accelerates pest resistance and harms beneficial pollinators."),
                ("Planting identical monocultures indefinitely without soil nutrient monitoring", "Depletes soil health and amplifies disease vulnerability."),
                ("Eliminating irrigation moisture sensors in drought-prone farmland", "Sensors optimize water-use efficiency."),
            ),
            explanation="IPM and data-guided precision agronomy balance global food security with soil microbiome conservation and reduced runoff.",
            focus_year=2025,
        ),
    ],
    "world_regional_languages": [
        DomainFact(
            concept="writing system typology across Arabic, Bengali, Hindi, Japanese, and Korean",
            correct="Hindi and Bengali use abugidas (Devanagari/Bengali-Assamese), Arabic uses an abjad, Korean Hangul is a featural alphabet, and Japanese combines kanji with syllabic kana",
            distractors=(
                ("All five languages use the exact same 26-letter Latin alphabet exclusively", "Each employs a distinct historical script system."),
                ("Korean Hangul is an undeciphered pictographic script with 50,000 unrelated symbols", "Hangul is a systematic 15th-century featural alphabet."),
                ("Arabic and Bengali are written strictly top-to-bottom from left to right", "Arabic is right-to-left horizontal; Bengali is left-to-right horizontal."),
            ),
            explanation="Classifying abjads, abugidas, featural alphabets, and morphosyllabic systems reveals how global scripts encode phonology and morphology.",
            focus_year=2024,
        ),
    ],
    "global_knowledge_milestones": [
        DomainFact(
            concept="global scientific and climate governance milestones spanning 1701 through 2027",
            correct="Linking Enlightenment empirical standards and the 1945 UN Charter through 2015 Paris Agreement stocktakes and 2027 regulatory/space milestones",
            distractors=(
                ("International scientific cooperation began only after the year 2010", "International metric conventions and observatories date back centuries."),
                ("The 18th century contained zero global maritime navigation breakthroughs", "John Harrison's marine chronometers revolutionized 18th-century longitude."),
                ("Global treaties automatically enforce uniform domestic tax rates across all countries", "International accords operate via sovereign ratification and compliance mechanisms."),
            ),
            explanation="Tracing institutional, scientific, and diplomatic milestones from 1701 to 2027 illuminates how global standards evolve over centuries.",
            focus_year=2027,
            is_scheduled_2027=False,
        ),
    ],
}

_LENS_TEMPLATES: dict[DifficultyLevel, list[str]] = {
    DifficultyLevel.ENTRY: [
        "Which statement accurately identifies {concept} in {subject} ({subtopic})?",
        "At the {edu_label} level, how is {concept} best defined within {subject} ({subtopic})?",
        "Identify the foundational principle behind {concept} for {subject} ({subtopic}).",
        "In {region} {subject} studies ({era}), which core fact describes {concept}?",
    ],
    DifficultyLevel.INTERMEDIATE: [
        "How would you apply {concept} to solve a standard {subtopic} problem in {subject} ({edu_label})?",
        "In a practical {region} {subject} scenario ({era}), which outcome follows directly from {concept}?",
        "Which applied interpretation correctly uses {concept} within {subtopic}?",
        "When comparing standard {subtopic} methods in {subject}, what distinguishes {concept}?",
    ],
    DifficultyLevel.ADVANCED: [
        "Analyze the underlying mechanism of {concept} in {subject} ({subtopic}, {era}): which evaluation is rigorously accurate?",
        "A student misapplies {concept} in an {edu_label} {subtopic} assessment. Which statement correctly resolves the misconception?",
        "Evaluating cross-concept trade-offs in {subject} ({subtopic}) across {region} ({era}), which conclusion holds for {concept}?",
        "Which diagnostic statement best distinguishes {concept} from common analytical pitfalls in {subtopic}?",
    ],
    DifficultyLevel.EXPERT: [
        "At the {edu_label} / Senior tier, critically synthesize {concept} within {subject} ({subtopic}, {era}): which position withstands rigorous scrutiny?",
        "In a high-stakes {region} research or executive review ({era}), which criterion governs {concept} in {subtopic}?",
        "Adjudicating competing models of {concept} in {subject} ({subtopic}), which formulation remains valid under boundary conditions?",
        "From a principal-specialist perspective ({edu_label}), which framework most rigorously anchors {concept}?",
    ],
}


def _select_focus_year(base_year: int, temporal: TemporalContext, variant_index: int) -> tuple[int, bool]:
    """Clamp or map a fact's anchor year smoothly into the requested [year_start, year_end] window."""
    if temporal.year_start <= base_year <= temporal.year_end:
        return base_year, False
    span = temporal.year_end - temporal.year_start
    if span == 0:
        return temporal.year_start, (temporal.year_start == 2027)
    chosen = temporal.year_start + ((variant_index * 19 + base_year) % (span + 1))
    return chosen, False


def _make_custom_domain_fact(topic: ResolvedTopic, temporal: TemporalContext, region: str, variant_index: int) -> DomainFact:
    """Synthesize a structured domain fact for arbitrary world custom topics."""
    focus = topic.custom_topic or topic.display_name
    year, _ = _select_focus_year(2025, temporal, variant_index)
    lenses = [
        (
            f"core structural drivers of {focus} in {region}",
            f"Contextual evidence, local resource dynamics, and historical institutional evolution govern {focus} in {region}",
            (
                (f"{focus} operates identically everywhere with zero geographic or cultural influence", "Ignores regional and ecological context."),
                (f"{focus} can be understood solely by ignoring primary empirical data", "Contradicts evidence-based inquiry."),
                (f"{focus} has no measurable links to economic, social, or technical systems", "Overlooks interdisciplinary interdependence."),
            ),
            f"Analyzing {focus} in {region} ({temporal.label}) requires grounding theory in regional context, primary evidence, and systemic interactions.",
        ),
        (
            f"evaluation metrics and sustainability of {focus} ({temporal.label})",
            f"Rigorous assessment of {focus} balances measurable quality outcomes, stakeholder resilience, and long-term adaptability",
            (
                (f"Short-term unverified anecdotes replace systematic evaluation in {focus}", "Fails empirical reliability standards."),
                (f"Historical developments prior to the current decade never affect {focus}", "Ignores path-dependent historical foundations."),
                (f"Excluding local practitioners improves accuracy when assessing {focus}", "Omits vital domain expertise."),
            ),
            f"Effective evaluation of {focus} combines quantitative benchmarks with qualitative domain context across {temporal.label}.",
        ),
    ]
    concept, correct, distractors, expl = lenses[variant_index % len(lenses)]
    return DomainFact(
        concept=concept,
        correct=correct,
        distractors=distractors,
        explanation=expl,
        focus_year=year,
        is_scheduled_2027=False,
    )


def generate_curated_question(
    *,
    topic: ResolvedTopic,
    education_level: EducationLevel,
    difficulty: DifficultyLevel,
    question_type: QuestionType,
    temporal: TemporalContext,
    region: str,
    language: str,
    variant_index: int,
) -> QuestionItem:
    """Generate a domain-authentic, level- and difficulty-calibrated offline question for any topic."""
    edu_profile = EDUCATION_PROFILES[education_level]
    diff_profile = DIFFICULTY_PROFILES[difficulty]

    if topic.is_custom or topic.slug not in DOMAIN_FACTS:
        fact = _make_custom_domain_fact(topic, temporal, region, variant_index)
    else:
        facts = DOMAIN_FACTS[topic.slug]
        in_window = [
            f for f in facts if temporal.year_start <= f.focus_year <= temporal.year_end
        ]
        pool = in_window if in_window else facts
        fact = pool[variant_index % len(pool)]

    focus_year, _ = _select_focus_year(fact.focus_year, temporal, variant_index)
    is_sched = fact.is_scheduled_2027 if (focus_year == 2027 and fact.focus_year == 2027) else False
    epistemic = classify_epistemic_status(focus_year, is_scheduled_event=is_sched)

    templates = _LENS_TEMPLATES[difficulty]
    template = templates[variant_index % len(templates)]

    subject_label = topic.display_name
    subtopic_label = topic.custom_topic if topic.custom_topic else topic.subtopic
    concept_phrase = fact.concept
    if topic.custom_topic and not topic.is_custom:
        concept_phrase = f"{fact.concept} applied to {topic.custom_topic}"

    prefixes: list[str] = []
    if epistemic == EpistemicStatus.ANALYTICAL_PROJECTION_2027:
        prefixes.append("[2027 Analytical Scenario]")
    elif epistemic == EpistemicStatus.SCHEDULED_2027:
        prefixes.append("[Scheduled 2027 Milestone]")
    if variant_index >= len(templates):
        prefixes.append(f"(Case {variant_index + 1} — {region}, {focus_year})")
    prefix_str = f"{' '.join(prefixes)} " if prefixes else ""

    # Age-friendly phrasing for early childhood levels
    if education_level in {EducationLevel.NURSERY, EducationLevel.KINDERGARTEN, EducationLevel.GRADE_1}:
        base_stem = (
            f"{prefix_str}[{edu_profile.label}] Let's explore {subject_label} ({subtopic_label}): "
            f"Which answer is right about {concept_phrase}?"
        )
    else:
        base_stem = prefix_str + template.format(
            concept=concept_phrase,
            subject=subject_label,
            subtopic=subtopic_label,
            edu_label=edu_profile.label,
            region=region,
            era=f"{focus_year} within {temporal.label}",
        )

    points = max(1, round(edu_profile.base_points * diff_profile.point_multiplier))
    est_time = max(15, round(edu_profile.base_time_seconds * diff_profile.time_multiplier))

    options: list[OptionItem] = []
    canonical_text = fact.correct
    correct_answer = fact.correct
    final_stem = base_stem

    if question_type == QuestionType.MCQ_SINGLE:
        options = [OptionItem(label="A", text=fact.correct, misconception_note=None)]
        for idx, (d_text, d_note) in enumerate(fact.distractors):
            options.append(OptionItem(label=chr(ord("B") + idx), text=d_text, misconception_note=d_note))
        correct_answer = "A"
    elif question_type == QuestionType.MCQ_MULTI:
        second_correct = (
            f"This principle in {subtopic_label} is supported by {edu_profile.band.lower()} curriculum standards ({focus_year})."
        )
        options = [
            OptionItem(label="A", text=fact.correct, misconception_note=None),
            OptionItem(label="B", text=second_correct, misconception_note=None),
            OptionItem(label="C", text=fact.distractors[0][0], misconception_note=fact.distractors[0][1]),
            OptionItem(label="D", text=fact.distractors[1][0], misconception_note=fact.distractors[1][1]),
        ]
        correct_answer = "A,B"
        canonical_text = f"{fact.correct}; {second_correct}"
        final_stem = f"[Select all that apply] {base_stem}"
    elif question_type == QuestionType.TRUE_FALSE:
        make_true = (variant_index % 2) == 0
        claim = fact.correct if make_true else fact.distractors[0][0]
        final_stem = f"{prefix_str}True or False ({edu_profile.label} | {subject_label} — {subtopic_label}, {focus_year}): {claim}."
        options = [
            OptionItem(label="A", text="True"),
            OptionItem(label="B", text="False"),
        ]
        correct_answer = "A" if make_true else "B"
        canonical_text = "True" if make_true else "False"
    elif question_type == QuestionType.FILL_IN_BLANK:
        final_stem = f"{prefix_str}Complete the {edu_profile.label} statement on {concept_phrase} ({focus_year}): ________."
        correct_answer = fact.correct
    elif question_type == QuestionType.CASE_STUDY:
        final_stem = (
            f"{prefix_str}Case Study ({edu_profile.label} | {diff_profile.label} | {region}, {focus_year}): "
            f"Examine {concept_phrase} in {subject_label} ({subtopic_label}). "
            f"Provide a structured recommendation or scholarly critique with supporting justification."
        )
        correct_answer = fact.correct
    else:
        # short_answer or worked_calculation
        final_stem = f"{base_stem} Provide a concise, complete answer with justification."
        correct_answer = fact.correct

    full_explanation = (
        f"{fact.explanation} [Calibrated for {edu_profile.label} | {diff_profile.label} "
        f"({diff_profile.bloom_level}) | Region: {region} | Epistemic tag: {epistemic.value}]"
    )

    c_hash = compute_content_hash(
        final_stem,
        subject_label,
        subtopic_label,
        education_level.value,
        difficulty.value,
    )
    return QuestionItem(
        id=str(uuid.uuid4()),
        content_hash=c_hash,
        subject=subject_label,
        subtopic=subtopic_label,
        education_level=education_level,
        difficulty=difficulty,
        bloom_level=diff_profile.bloom_level,
        question_type=question_type,
        region=region,
        language=language,
        time_period=TimePeriodMeta(
            year_or_range=temporal.label,
            focus_year=focus_year,
            epistemic_status=epistemic,
        ),
        question_text=final_stem,
        options=options,
        correct_answer=correct_answer,
        canonical_answer_text=canonical_text,
        explanation=full_explanation,
        points=points,
        estimated_time_seconds=est_time,
        tags=[
            topic.slug,
            subtopic_label.lower().replace(" ", "_"),
            education_level.value,
            difficulty.value,
            epistemic.value,
        ],
    )
