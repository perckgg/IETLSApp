from backend.src.app.services.dictionary_service import normalize_dictionary_response


def test_normalize_dictionaryapi_dev_response() -> None:
    raw = [
        {
            "word": "mitigate",
            "phonetic": "/mitigate/",
            "phonetics": [{"text": "/mitigate/", "audio": "https://example.com/audio.mp3"}],
            "meanings": [
                {
                    "partOfSpeech": "verb",
                    "definitions": [
                        {
                            "definition": "to make something less harmful",
                            "example": "Policy can mitigate risk.",
                            "synonyms": ["reduce"],
                            "antonyms": [],
                        }
                    ],
                }
            ],
        }
    ]

    result = normalize_dictionary_response("mitigate", raw)

    assert result.lemma == "mitigate"
    assert result.part_of_speech == "verb"
    assert result.audio_url == "https://example.com/audio.mp3"
    assert result.definitions[0].definition_en == "to make something less harmful"
