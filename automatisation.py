import os
import schedule
import time
from datetime import datetime, timedelta
from cmd_sender import header_parser, cmd_video_gen
from tiktok_uploader.upload import upload_video

# Paramètres
DAILY_UPLOAD = False
PLANIFICATION = True

# Fonction permettant de générer une nouvelle vidéo et de l'upload sur tik tok
# Elle s'execute à la fréquence configurée
def poster_nouvelle_video():

    # Choix du navigateur
    NAVIGATEUR = "chrome"

    # On récupère les listes de fichiers
    liste_videos = os.listdir("resultats")
    liste_histoires = os.listdir("histoires")

    liste_videos_temp = liste_videos.copy()

    # On retire les vidéos déjà publiées de la liste
    for video in liste_videos_temp:
        chemin_histoire_completee = "completion/" + video
        chemin_histoire_completee = chemin_histoire_completee.replace("mp4", "txt")

        if os.path.isfile(chemin_histoire_completee):
            liste_videos.remove(video)


    # On regarde d'abord à quelle date on doit planifier le post, et si cela est possible
    # Date du jour
    date_actuelle = datetime.today()

    # Date maximale possible
    date_max = date_actuelle + timedelta(days=10)

    # Récupération de la date du dernier post planifié
    fichier_planification = open("config/planification.txt")
    contenu_fichier = fichier_planification.read()
    fichier_planification.close()

    if contenu_fichier == "":
        date_actuelle = date_actuelle.replace(hour=9, minute=0, second=0)
        contenu_fichier = str(date_actuelle.strftime("%Y-%m-%d %H:%M:%S"))

    date_dernier_post = datetime.strptime(contenu_fichier, "%Y-%m-%d %H:%M:%S")

    # Calcul de la date du post actuel par rapport au dernier prévu
    if date_dernier_post.hour == 9:
        date_post = date_dernier_post.replace(hour=21, minute=0, second=0)

    else:
        date_dernier_post = date_dernier_post + timedelta(days=1)
        date_post = date_dernier_post.replace(hour=9, minute=0, second=0)


    # Dans le cas où il y a déjà assez de posts prévus (dans un laps de 10 jours)
    if date_post > date_max:

        print("Il y a déjà assez de posts prévus !")
        return

    # On regarde d'abord s'il n'y a pas de vidéo déjà existante dans le dossier
    if len(liste_videos) != 0:

        # On trie la liste de vidéos par ordre croissant
        liste_videos.sort()

        # Création du chemin du fichier
        chemin_video = "resultats/" + liste_videos[0]

        # On récupère les informations du post
        chemin_histoire = "histoires/" + liste_videos[0]
        chemin_histoire = chemin_histoire.replace("mp4", "txt")
        param = header_parser(chemin_histoire)

        description = param["description"]
        hashtags = ""

        # On récupère les hashtags prédéfinis si l'option est activée
        if param["hashtags_pre"] == "True":
            file = open("config/default_hashtags.txt", encoding="utf-8")
            hashtags = file.read()

        # On joint les hashtags prédéfinis (s'il y en a) et les hashtags custom du post
        hashtags = hashtags + param["hashtags"]

        # On sépare les éléments par le caractère ';'
        mots = hashtags.strip().split(';')

        # On ajoute '#' devant chaque mot non vide, puis on les rejoint par un espace
        hashtags = ' '.join(f'#{mot}' for mot in mots if mot)

        # On ajoute les hashtags à la description du post
        description = description + " " + hashtags

        # On upload la vidéo sur Tik Tok
        upload_video(chemin_video, description=description, cookies="config/cookies.txt", schedule=date_post, browser=NAVIGATEUR)

        # Confirmation
        confirmation = "La vidéo %s a bien été publiée sur Tik Tok à la date %s" % (chemin_video, datetime.now())
        print(confirmation)

        # On déplace le fichier histoire complété dans le dossier prévu à cet effet
        chemin_histoire_completee = "completion/" + liste_videos[0]
        chemin_histoire_completee = chemin_histoire_completee.replace("mp4", "txt")
        os.rename(chemin_histoire, chemin_histoire_completee)

        # On enregistre la date du post
        fichier_planification = open("config/planification.txt", "w")
        fichier_planification.write(str(date_post))

    else:
        # Dans le cas où aucune vidéo n'est déjà existante
        # On génère une vidéo à partir du fichier texte le plus ancien dans le dossier d'histoires

        # On regarde d'abord si le dossier d'histoires est vide
        if len(liste_histoires) == 0:

            print("Aucune histoire disponible ! Veuillez en rajouter une au plus vite !")

            return

        else:

            # Dans le cas où une histoire est disponible
            # On trie la liste par ordre croissant pour récupérer l'histoire la plus ancienne
            liste_histoires.sort()

            # Création du chemin du fichier
            chemin_histoire = "histoires/" + liste_histoires[0]

            # Génération de la vidéo de l'histoire
            cmd_video_gen(chemin_histoire)

            # On récupère le chemin de la vidéo générée
            chemin_video_generee = "resultats/" + liste_histoires[0]
            chemin_video_generee = chemin_video_generee.replace("txt", "mp4")

            # On récupère les informations du post
            param = header_parser(chemin_histoire)

            description = param["description"]
            hashtags = ""

            # On récupère les hashtags prédéfinis si l'option est activée
            if param["hashtags_pre"] == "True":
                file = open("config/default_hashtags.txt", encoding="utf-8")
                hashtags = file.read()

            # On joint les hashtags prédéfinis (s'il y en a) et les hashtags custom du post
            hashtags = hashtags + param["hashtags"]

            # On sépare les éléments par le caractère ';'
            mots = hashtags.strip().split(';')

            # On ajoute '#' devant chaque mot non vide, puis on les rejoint par un espace
            hashtags = ' '.join(f'#{mot}' for mot in mots if mot)

            # On ajoute les hashtags à la description du post
            description = description + " " + hashtags

            # On upload la vidéo sur Tik Tok
            upload_video(chemin_video_generee, description=description, cookies="config/cookies.txt", schedule=date_post, browser=NAVIGATEUR)

            # Confirmation
            confirmation = "La vidéo %s a bien été publiée sur Tik Tok à la date %s" % (chemin_video_generee, datetime.now())
            print(confirmation)

            # On déplace le fichier histoire complété dans le dossier prévu à cet effet
            chemin_histoire_completee = "completion/" + liste_histoires[0]
            chemin_histoire_completee = chemin_histoire_completee.replace("mp4", "txt")
            os.rename(chemin_histoire, chemin_histoire_completee)

            # On enregistre la date du dernier post
            fichier_planification = open("config/planification.txt", "w")
            fichier_planification.write(str(date_post))


# Planification des uploads
schedule.every().day.at("09:00", "Europe/Paris").do(poster_nouvelle_video)


if __name__ in {"__main__", "__mp_main__"}:

    # Boucle de daily upload
    while DAILY_UPLOAD:
        schedule.run_pending()
        time.sleep(1)

    # Algorithme de planification des uploads
    # (à run une seule fois, demande à l'ordinateur de calculer mais beaucoup moins coûteux)
    nb_fichiers = len(os.listdir("histoires"))

    print("Il y a %d fichier(s) à publier !" % nb_fichiers)

    for i in range(nb_fichiers):
        print("=== NOUVEAU FICHIER ===")
        poster_nouvelle_video()
