from app.nlp.intent_classifier import IntentClassifier
c=IntentClassifier()
def test_status(): assert c.predict("What is the status of my claim?").intent=="claim_status"
def test_documents(): assert c.predict("What documents do I need?").intent=="claim_documents"
def test_payment(): assert c.predict("When will I get payment?").intent=="claim_payment"
