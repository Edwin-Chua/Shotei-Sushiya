"""Opening dialogue and document beats; progression stays in Scene 1."""

from game.shared.journal.documents import LETTER, MAP as MAP_DOC, MENU


def build_scripts(player_name, player_voice, character, begin_boat, begin_departure):
    me = player_name
    voice = player_voice
    female = character == "female"
    who = ("a girl named Shotei" if female
           else f"a young angler named {me}")
    she = "She" if female else "He"

    def say(speaker, voice_key, text):
        return ("say", speaker, voice_key, text)

    narrator = ("", None)
    return {
        "intro": [
            say(*narrator, f"Far away from the mainland, on a small and "
                           f"peaceful island, lives {who}."),
            say(*narrator, f"{she} owns a little restaurant called Shotei "
                           f"Sushiya, where {she.lower()} serves delicious "
                           "food to island visitors."),
            say(*narrator, "It is a quiet morning. Walk around with WASD, "
                           "hop with SPACE, and hold E to talk to people."),
            ("do", begin_boat),
        ],
        "delivery": [
            say("Postman", "postman",
                f"Good morning, {me}! A small boat does not bring post "
                "every day. I have a letter for you."),
            ("doc", LETTER),
            say(me, voice, "Mama and Papa are coming to visit! I had "
                           "better get cooking."),
            say("Postman", "postman",
                "There is a package too. An archipelago map, and a menu "
                "listing the ingredients you will need to collect."),
            ("doc", MAP_DOC),
            ("doc", MENU),
            say(me, voice, "Well... I guess I'm going on an adventure."),
            say(me, voice, "Thank you so much for bringing it all the way "
                           "out here!"),
            say("Postman", "postman",
                "My pleasure! Safe travels, and good luck with the feast."),
            ("do", begin_departure),
        ],
        "closing": [
            say(me, voice, "Alright... time to go shopping!"),
            say(*narrator, "Next objective: travel to Momoshima Fishing "
                           "Island and collect seafood. Press M to open "
                           "the map and pick an island to sail to."),
        ],
    }
