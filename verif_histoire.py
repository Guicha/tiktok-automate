import os
import edge_tts
import librosa

from video_gen import VOIX_HOMME

FICHIER_VERIF_NARRATION = "verif_narration.mp3"

# Fonction de génération de la narration
async def generate_narration(text):
    try:
        output_file = os.path.join(os.getcwd(), FICHIER_VERIF_NARRATION)
        word_boundary_counter = 0
        communicate = edge_tts.Communicate(str(text), VOIX_HOMME)

        with open(FICHIER_VERIF_NARRATION, "wb") as file:

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    file.write(chunk["data"])
                if chunk["type"] == "WordBoundary":
                    word_boundary_counter = word_boundary_counter + 1
                    #server.progress_bar.value = word_boundary_counter / len(text.split())

        return output_file
    except Exception as e:
        print(f"Erreur lors de la génération de la narration: {e}")
        return None

def verif_longueur(min, max):

    duree = librosa.get_duration(path=FICHIER_VERIF_NARRATION)

    if (duree >= min and duree <= max):

        return (True, duree)

    else:
        return (False, duree)