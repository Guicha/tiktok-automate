# Bibliothèques
import edge_tts
import asyncio
import os
import random
import argparse
import re

from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip
from moviepy.video.VideoClip import TextClip
from moviepy.video.tools.subtitles import SubtitlesClip

# Constantes
FICHIER_NARRATION = "narration.mp3"
FICHIER_SOUS_TITRES = "sous_titres.srt"
FICHIER_FOND_MINECRAFT_1 = "fonds/video_minecraft1.mp4"

VOIX_HOMME = "en-US-AndrewMultilingualNeural"
VOIX_FEMME = "en-US-AvaMultilingualNeural"

# Parametres
arg_histoire = ""
arg_fond = ""
arg_voix = ""

# Nettoyage du header (CELA NE MODIFIE PAS LE FICHIER, JUSTE LE STRING QUI EN SORT)
def nettoyage_header(texte):

    balise = "[header]"

    # La regex va chercher une portion de texte commençant par [header],
    # suivie de n'importe quel caractère (même sur plusieurs lignes) de manière non-gourmande,
    # et se terminant par [header]. La fonction re.escape permet de gérer correctement
    # la chaîne si jamais elle contient des caractères spéciaux.
    pattern = re.compile(re.escape(balise) + r'.*?' + re.escape(balise), re.DOTALL)

    # Supprime tout le bloc correspondant à la regex
    cleaned_text = re.sub(pattern, '', texte)

    # Nettoyage des espaces ou retours à la ligne en début et fin de chaîne
    return(cleaned_text.strip())

# Fonction de génération de la narration
async def generate_narration(text):
    try:
        output_file = os.path.join(os.getcwd(), FICHIER_NARRATION)

        communicate = edge_tts.Communicate(text, arg_voix)
        submaker = edge_tts.SubMaker()

        with open(FICHIER_NARRATION, "wb") as file:

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    file.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    submaker.feed(chunk)

            with open(FICHIER_SOUS_TITRES, "w", encoding="utf-8") as file:
                file.write(submaker.get_srt())

        return output_file
    except Exception as e:
        print(f"Erreur lors de la génération de la narration: {e}")
        return None

# Fonction de création de la vidéo
def create_video(input_video_file, input_audio_file, input_sub_file, output_file):
    try:
        output_path = os.path.join(os.getcwd(), output_file)

        # Load video and audio
        video = VideoFileClip(input_video_file)
        audio = AudioFileClip(input_audio_file)

        # Calculate audio duration and select a video slice
        audio_duration = audio.duration
        max_start_time = max(0, video.duration - audio_duration)
        start_time = random.uniform(0, max_start_time)
        end_time = start_time + audio_duration
        video_slice = video.subclip(start_time, end_time)

        # Crop video to fit TikTok's 9:16 aspect ratio
        target_aspect_ratio = 9 / 16
        video_width, video_height = video_slice.size
        current_aspect_ratio = video_width / video_height

        if current_aspect_ratio > target_aspect_ratio:
            # Crop width (landscape video)
            new_width = int(video_height * target_aspect_ratio)
            crop_x1 = (video_width - new_width) // 2
            crop_x2 = crop_x1 + new_width
            video_cropped = video_slice.crop(x1=crop_x1, x2=crop_x2)
        else:
            # Crop height (portrait video)
            new_height = int(video_width / target_aspect_ratio)
            crop_y1 = (video_height - new_height) // 2
            crop_y2 = crop_y1 + new_height
            video_cropped = video_slice.crop(y1=crop_y1, y2=crop_y2)

        # Add audio to the cropped video
        video_with_audio = video_cropped.set_audio(audio)

        sub_generator = lambda txt: TextClip(txt,
                                         font="impact",
                                         fontsize=60,
                                         color="red",
                                         stroke_color="white",
                                         stroke_width=2,
                                         method='caption',
                                         size=video_with_audio.size)

        sub_clip = SubtitlesClip(input_sub_file, sub_generator)

        result = CompositeVideoClip((video_with_audio, sub_clip), size=video_with_audio.size)

        result.write_videofile(output_path,
                               fps=50,
                               temp_audiofile="temp-audio.m4a",
                               remove_temp=True,
                               codec="libx264",
                               audio_codec="aac")


        # Ensure the file exists before returning
        return output_path if os.path.exists(output_path) else None

    except Exception as e:
        print(f"Error creating video: {e}")
        return None


if __name__ == "__main__":

    # Création du parser
    parser = argparse.ArgumentParser()

    parser.add_argument("-t", "--histoire", help="Chemin du fichier contenant le texte de l'histoire")
    parser.add_argument("-f", "--fond", default=FICHIER_FOND_MINECRAFT_1, choices=[FICHIER_FOND_MINECRAFT_1],
                        help="Choix du fond vidéo")
    parser.add_argument("-v", "--voix", choices=["h", "f"], help="Choix de la voix TTS")

    args = parser.parse_args()

    if args.histoire:
        arg_histoire = args.histoire

    if args.fond:
        arg_fond = args.fond

    if args.voix:
        if args.voix == "h":
            arg_voix = VOIX_HOMME
        elif args.voix == "f":
            arg_voix = VOIX_FEMME

    # Fichier résultat
    fichier_resultat = "resultats/" + os.path.splitext(os.path.basename(arg_histoire))[0] + ".mp4"

    # Combine the title and body for narration
    fichier_histoire = open(arg_histoire, "r+", encoding="utf-8")
    texte_histoire = nettoyage_header(fichier_histoire.read())

    # File paths
    input_video = os.path.join(os.getcwd(), arg_fond)  # Path to test video
    input_audio = os.path.join(os.getcwd(), FICHIER_NARRATION)  # Path to generated narration audio
    input_sub = os.path.join(os.getcwd(), FICHIER_SOUS_TITRES) # Output subtitles file name
    output_video = os.path.join(os.getcwd(), fichier_resultat)  # Output video file name

    # Generate narration audio from the fetched story
    loop = asyncio.get_event_loop_policy().get_event_loop()
    try:
        print("Création de la narration audio...")
        narration_path = loop.run_until_complete(generate_narration(texte_histoire))
    finally:
        loop.close()


    # Create the video with the narration audio
    if narration_path and os.path.exists(input_video):
        print("Creation de la video...")
        video_path = create_video(input_video, input_audio, input_sub, output_video)
        if video_path:
            print(f"Vidéo créée: {video_path}")
        else:
            print("Erreur : création de la vidéo impossible.")
    else:
        print("Erreur : Fichier de fond ou de narration introuvable.")


    # Suppression des fichiers temporaires
    os.remove(FICHIER_NARRATION)
    os.remove(FICHIER_SOUS_TITRES)



