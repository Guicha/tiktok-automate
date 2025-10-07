import os

def header_parser(fichier):

    # On suppose que le fichier est déjà existant (on a vérifié avant)
    balise = "[header]"
    file = open(fichier, encoding="utf-8")
    contenu_fichier = file.read()

    # On cherche la position de la premiere balise
    balise_debut = contenu_fichier.find(balise)

    # On saute la longueur de la balise (pour ne pas l'inclure dans le string final)
    balise_debut += len(balise)

    # On cherche la position de la deuxieme balise
    balise_fin = contenu_fichier.find(balise, balise_debut)

    # On extrait le contenu
    contenu_header = contenu_fichier[balise_debut:balise_fin].strip()
    contenu_header = contenu_header.replace("\n", "")

    # On sépare les différents champs du header
    champs_header = contenu_header.split("¤")

    # Mise en forme des paramètres sous forme de dictionnaire
    dictionnaire = {}
    for champ in champs_header:
        if "=" in champ:
            # On sépare sur le premier "=" pour éviter les erreurs si les valeurs contiennent "="
            cle, valeur = champ.split("=", 1)
            dictionnaire[cle.strip()] = valeur.strip()

    return dictionnaire

# Inutilisé
def cmd_video_gen(fichier):

    # Extraction des paramètres du header contenu dans le fichier
    param = header_parser(fichier)

    # Création de la commande
    commande = "python video_gen.py -t %s -f %s -v %s" % (fichier, param["fond"], param["voix"])

    os.system(commande)

#cmd_video_gen("histoires/cock.txt")