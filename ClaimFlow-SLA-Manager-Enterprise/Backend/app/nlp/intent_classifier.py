from dataclasses import dataclass
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .normalizer import normalize


@dataclass
class IntentResult:
    intent: str
    confidence: float
    rule_based: bool


EXAMPLES = {
    "greeting": [
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
    ],

    "claim_info": [
        "show my claim details",
        "claim information",
        "tell me about my claim",
        "claim details",
        "my claim information",
    ],

    "claim_status": [
        "what is the status of my claim",
        "where is my claim",
        "check claim status",
        "has my claim been processed",
        "is my claim approved",
        "claim progress",
        "claim status",
    ],

    "claim_documents": [
        "what documents are required",
        "which documents do I need",
        "documents for claim",
        "what should I submit",
        "required claim papers",
        "what documents should I provide",
    ],

    "claim_eligibility": [
        "am I eligible",
        "is this claim covered",
        "can I submit this claim",
        "does my policy cover this",
        "claim eligibility",
        "is my claim eligible",
    ],

    "claim_next_steps": [
        "what happens next",
        "what should I do next",
        "next step for my claim",
        "what is the process",
        "what happens after submission",
        "what are the next steps",
    ],

    "claim_payment": [
        "when will I get payment",
        "claim payment status",
        "when will the money arrive",
        "payment for my claim",
        "has payment been processed",
        "when will I receive the payment",
    ],

    "claim_help": [
        "I need help",
        "contact claims team",
        "talk to someone",
        "escalate my claim",
        "claim support",
        "I need claim support",
    ],
}


RULES = {
    "greeting": [
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
    ],

    "claim_info": [
        "details",
        "information",
        "claim details",
        "tell me about",
    ],

    "claim_status": [
        "progress",
        "processed",
        "approved",
        "where is my claim",
    ],

    "claim_documents": [
        "documents",
        "document",
        "papers",
        "what should i submit",
    ],

    "claim_eligibility": [
        "eligible",
        "eligibility",
        "covered",
        "coverage",
    ],

    "claim_next_steps": [
        "next",
        "process",
        "after submission",
    ],

    "claim_payment": [
        "payment",
        "money",
        "paid",
        "payout",
    ],

    "claim_help": [
        "help",
        "contact",
        "support",
        "escalate",
        "talk to",
    ],
}


class IntentClassifier:

    def __init__(self):
        self.intents = list(EXAMPLES.keys())

        self.texts = [
            example
            for intent in self.intents
            for example in EXAMPLES[intent]
        ]

        self.labels = [
            intent
            for intent in self.intents
            for _ in EXAMPLES[intent]
        ]

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english"
        )

        self.matrix = self.vectorizer.fit_transform(
            [normalize(text) for text in self.texts]
        )

    def keyword_match(self, keyword, text):
        keyword = normalize(keyword)

        # Multi-word phrase
        if " " in keyword:
            return keyword in text

        # Single word - use word boundary
        return re.search(
            rf"\b{re.escape(keyword)}\b",
            text
        ) is not None

    def predict(self, text: str) -> IntentResult:

        normalized = normalize(text)

        # Empty input
        if not normalized:
            return IntentResult(
                "unknown",
                0.0,
                True
            )

        # -----------------------------------
        # Rule-based intent detection
        # -----------------------------------

        best_rule = None
        best_count = 0

        for intent, keywords in RULES.items():

            count = sum(
                1
                for keyword in keywords
                if self.keyword_match(keyword, normalized)
            )

            if count > best_count:
                best_rule = intent
                best_count = count

        if best_rule:

            confidence = min(
                0.98,
                0.75 + (0.08 * best_count)
            )

            return IntentResult(
                best_rule,
                confidence,
                True
            )

        # -----------------------------------
        # TF-IDF NLP fallback
        # -----------------------------------

        query_vector = self.vectorizer.transform(
            [normalized]
        )

        scores = cosine_similarity(
            query_vector,
            self.matrix
        )[0]

        best_index = scores.argmax()
        best_score = float(scores[best_index])

        # -----------------------------------
        # Unknown intent threshold
        # -----------------------------------

        if best_score < 0.25:
            return IntentResult(
                "unknown",
                best_score,
                False
            )

        return IntentResult(
            self.labels[best_index],
            best_score,
            False
        )