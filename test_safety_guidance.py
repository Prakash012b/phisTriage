from safety_guidance import get_safety_guidance

# Test the phishing guidance.
print("PHISHING GUIDANCE")

for advice in get_safety_guidance("Phishing"):
    print("-", advice)

# Test the legitimate guidance.
print("\nLEGITIMATE GUIDANCE")

for advice in get_safety_guidance("Legitimate"):
    print("-", advice)

# Test the fallback guidance.
print("\nFALLBACK GUIDANCE")

for advice in get_safety_guidance("Unknown"):
    print("-", advice)