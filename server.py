import os
import asyncio
import sys
import nest_asyncio
import time
import platform
import shlex
from nicegui import ui

from verif_histoire import FICHIER_VERIF_NARRATION, generate_narration, verif_longueur
from cmd_sender import header_parser



# --- Configuration des dossiers ---
DIR_HISTOIRES = "histoires"
DIR_COMPLETION = "completion"
DIR_RESULTATS = "resultats"

FICHIER_OUVERT = ""

''' === SECTION CREATION === '''
def creer_bouton():
    # Réinitialiser la barre de chargement et le label résultat
    result_label.text = ""
    chargement.set_visibility(True)

    # Generate narration audio from the fetched story
    loop = asyncio.get_event_loop_policy().get_event_loop()
    nest_asyncio.apply(loop)
    try:
        loop.run_until_complete(generate_narration(story_input.value))
    except:
        print("Erreur lors de la création de la narration")

    chargement.set_visibility(False)

    if verif_longueur(bornes.value["min"], bornes.value["max"])[0]:

        result_label.text = "Histoire compatible (Durée : " + str(verif_longueur(bornes.value["min"], bornes.value["max"])[1]) + " s)"
        result_label.style("color: green; font-weight: bold;")

        if ajout_auto.value:
            nom_fichier = "histoires/" + str(time.time_ns()) + ".txt"
            header = "[header]fond=%s\n¤voix=%s\n¤description=%s\n¤hashtags_pre=%s\n¤hashtags=%s[header]" % (fond.value, voix.value, description_input.value, hashtags_pre.value, hashtags.value)
            with open(nom_fichier, "x", encoding="utf-8") as file:
                file.write(header)
                file.close()

            with open(nom_fichier, "a", encoding="utf-8") as file:
                file.write("\n\n")
                file.write(story_input.value)
                file.close()

            ui.notify("Histoire ajoutée", type='positive')
        else:
            ui.notify("Histoire compatible ; n'oubliez pas l'ajouter en cochant la case correspondante", type='warning')
    else:
        result_label.text = "Histoire non compatible (Durée : " + str(verif_longueur(bornes.value["min"], bornes.value["max"])[1]) + " s)"
        result_label.style("color: red; font-weight: bold;")

    os.remove(FICHIER_VERIF_NARRATION)

''' === SECTION EXPLORATEUR === '''
def lire_video(video):

    if (os.path.isfile(video)):
        lecteur_video.set_source(video)

    else:
        ui.notify("Fichier inaccessible ou inexistant", type='negative')

def get_fichiers(chemin_dossier):

    liste = os.listdir(chemin_dossier)
    dictionnaire = {}

    for fichier in liste:

        dictionnaire[fichier] = chemin_dossier + "/" + fichier

    return dictionnaire

def ouvrir_fichier(fichier):

    if (os.path.isfile(fichier)):

        global FICHIER_OUVERT
        FICHIER_OUVERT = fichier

        file = open(fichier, encoding="utf-8")

        editeur.set_value(file.read())
        editeur.set_enabled(True)

    else:
        ui.notify("Fichier inaccessible ou inexistant", type='negative')

def enregistrer_fichier():

    global FICHIER_OUVERT

    if (len(FICHIER_OUVERT) == 0):

        ui.notify("Aucun fichier ouvert")
        return

    # On nettoie l'input de l'utilisateur
    garbage = ['<div>', '</div>', '<br>', '</br>']

    texte = editeur.value

    for i in garbage:
        texte = texte.replace(i, "")

    with open(FICHIER_OUVERT, "w", encoding="utf-8") as f:
        f.write(texte)

    ui.notify("Fichier enregistré")

def supprimer_fichier():

    global FICHIER_OUVERT

    if (len(FICHIER_OUVERT) == 0):

        ui.notify("Aucun fichier ouvert")
        return

    os.remove(FICHIER_OUVERT)
    editeur.set_value("")

    FICHIER_OUVERT = ""

    ui.notify("Fichier supprimé")

    scroll_area_histoires.refresh()
    scroll_area_completion.refresh()
    scroll_area_videos.refresh()

async def generer_video(dialog, log):

    dialog.open()
    log.content = ''

    param = header_parser(FICHIER_OUVERT)
    commande = "python video_gen.py -t %s -f %s -v %s" % (FICHIER_OUVERT, param["fond"], param["voix"])

    commande = commande.replace('python', sys.executable)

    process = await asyncio.create_subprocess_exec(
        *shlex.split(commande, posix='win' not in sys.platform.lower()),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )

    # NOTE we need to read the output in chunks, otherwise the process will block
    output = ''
    while True:
        new = await process.stdout.read(4096)
        if not new:
            break
        output += new.decode()
        # NOTE the content of the markdown element is replaced every time we have new output
        log.content = f'```\n{output}\n```'

    ui.notify("Vidéo générée avec succès", type="positive")




@ui.refreshable
def scroll_area_histoires():

    with ui.scroll_area().classes('w-[350px] h-[290px] border'):
        dico = get_fichiers(DIR_HISTOIRES)
        for fichier in dico:
            fichier_chip = fichier
            with ui.chip(fichier, icon='description', on_click=lambda fichier_chip=fichier_chip: ouvrir_fichier(dico[fichier_chip])):
                with ui.context_menu():
                    chemin_video = "resultats/" + fichier_chip
                    chemin_video = chemin_video.replace(".txt", ".mp4")
                    ui.menu_item("Lire la vidéo", on_click=lambda chemin_video=chemin_video: lire_video(chemin_video))

@ui.refreshable
def scroll_area_completion():

    with ui.scroll_area().classes('w-[350px] h-[290px] border'):
        dico = get_fichiers(DIR_COMPLETION)
        for fichier in dico:
            fichier_chip = fichier
            with ui.chip(fichier, icon='description', color='orange', on_click=lambda fichier_chip=fichier_chip: ouvrir_fichier(dico[fichier_chip])):
                with ui.context_menu():
                    chemin_video = "resultats/" + fichier_chip
                    chemin_video = chemin_video.replace(".txt", ".mp4")
                    ui.menu_item("Lire la vidéo", on_click=lambda chemin_video=chemin_video: lire_video(chemin_video))

@ui.refreshable
def scroll_area_videos():

    with ui.scroll_area().classes('w-[350px] h-[290px] border'):
        dico = get_fichiers(DIR_RESULTATS)
        for fichier in dico:
            fichier_chip = fichier
            with ui.chip(fichier, icon='movie', color='pink', on_click=lambda fichier_chip=fichier_chip: lire_video(dico[fichier_chip])):
                with ui.context_menu():
                    chemin_histoire = "histoires/" + fichier_chip
                    chemin_histoire = chemin_histoire.replace(".mp4", ".txt")
                    ui.menu_item("Ouvrir le fichier", on_click=lambda chemin_histoire=chemin_histoire: ouvrir_fichier(chemin_histoire))



if __name__ in {"__main__", "__mp_main__"}:

    with ui.column().style("width: 1000px; margin: auto; padding: 20px;") as main_layout:

        with ui.tabs() as tabs:
            ui.tab('auto', label='Automatisation', icon='event')
            ui.tab('explo', label='Explorateur', icon='folder')
            ui.tab('creation', label='Création', icon='add')
            ui.tab('config', label='Configuration', icon='settings')
            ui.tab('perf', label='Performances', icon='paid').\
                tooltip("L'onglet performances sera disponible à l'avenir").\
                set_enabled(False)

        with ui.tab_panels(tabs, value='auto').classes('w-full'):

            with ui.tab_panel('auto'):

                ui.label("Automatisation").style("font-size: 1.5rem; font-weight: bold;")

                activation_automatisation = ui.switch("Activer l'automatisation", value=True).tooltip("L'automatisation est pour l'instant activée par défaut. Ce paramètre sera modifiable dans de futures mises à jours.")
                activation_automatisation.set_enabled(False)

                ui.label("L'automatisation actuelle est configurée sur : 1 upload / jour à 9-h. Ce paramètre sera modifiable à l'avenir.")

                # On lance le script d'automatisation indépendant
                #subprocess.Popen("venv/Scripts/python.exe automatisation.py", shell=False)

            with ui.tab_panel('explo'):

                ui.label("Explorateur de fichiers").style("font-size: 1.5rem; font-weight: bold;")

                ui.button("Rafraichir", on_click=lambda: [scroll_area_histoires.refresh(), scroll_area_completion.refresh(), scroll_area_videos.refresh()])

                with ui.grid(rows=2, columns=2):

                    # Liste de fichiers txt histoire
                    with ui.card().style('width: 400px; height: 300px'):

                        with ui.tabs() as tabs:
                            ui.tab('Histoires')
                            ui.tab('Completion')

                        with ui.tab_panels(tabs, value='Histoires'):

                            with ui.tab_panel('Histoires'):
                                scroll_area_histoires()

                            with ui.tab_panel('Completion'):
                                scroll_area_completion()



                    # Liste de fichiers vidéo
                    with ui.card().style('width: 400px; height: 300px'):

                        with ui.tabs() as tabs:
                            ui.tab('Videos')

                        with ui.tab_panels(tabs, value='Videos'):

                            with ui.tab_panel('Videos'):
                                scroll_area_videos()



                    # Editeur de texte
                    with ui.card().style('width: 400px; height: 300px'):

                        editeur = ui.editor().style('max-height: 200px; white-space: pre-wrap; overflow: auto')
                        editeur.set_enabled(False)

                        with ui.row():

                            ui.button("", icon='save', on_click=lambda: enregistrer_fichier()).tooltip("Enregistrer")

                            ui.button("", icon='delete', color='red', on_click=lambda: supprimer_fichier()).tooltip("Supprimer")

                            # Generateur (pré création du dialog)
                            with ui.dialog() as dialog_generation, ui.card():
                                log_generation_video = ui.markdown().style("width: 500px; height: 750px; white-space: pre-wrap; overflow: auto")

                            ui.button("", icon='rocket', color='green', on_click=lambda: generer_video(dialog_generation, log_generation_video)).tooltip("Générer la vidéo")

                    # Lecteur de vidéo
                    with ui.card().style('width: 400px; height: 300px'):

                        lecteur_video = ui.video("").style("height: 280px")

            with ui.tab_panel('creation'):

                ui.label("Créer une nouvelle vidéo").style("font-size: 1.5rem; font-weight: bold;")

                ui.label("Durée acceptable (en secondes)")
                bornes = ui.range(min=0, max=180, value={"min": 60, "max": 180}).props("label-always snap")

                # Option : ajout auto
                ajout_auto = ui.switch("Automatiquement ajouter le fichier si l'histoire est compatible", value=True)

                # Zone de texte encadrée et spacieuse
                story_input = ui.textarea(placeholder="Histoire à générer...", on_change=lambda e: result_label.set_text(None if not e.value else result_label.text))\
                    .style("width: 100%; border: 1px solid #ccc; border-radius: 4px; padding: 10px; margin-top: 10px;")\
                    .props("clearable")

                # === Paramètres de la vidéo générée ===
                # Choix du fond de la vidéo
                options_fond = {'fonds/video_minecraft1.mp4': 'Minecraft 1 (30 mins)'}
                fond = ui.select(options=options_fond, label="Fond vidéo", value='fonds/video_minecraft1.mp4')

                # Choix de la voix
                ui.label("Sexe de la voix TTS")
                options_voix = {'h': 'Homme', 'f': 'Femme'}
                voix = ui.radio(options=options_voix).props("inline")

                # Zone de texte pour la description du post
                description_input = ui.textarea(placeholder="Description du post...")\
                    .style("width: 100%; border: 1px solid #ccc; border-radius: 4px; padding: 10px; margin-top: 10px;")\
                    .props("clearable")

                # Option : utiliser les hashtags prédéfinis
                hashtags_pre = ui.switch("Utiliser les hashtags prédéfinis", value=True)

                # Hashtags
                ui.label("Hashtags du post : séparer les hashtags par des \";\" sans inclure le caractère \"#\"")
                hashtags = ui.input(placeholder="Hashtags du post...").style("width: 50%")

                # Bouton "Créer"
                ui.button(
                    "Créer",
                    on_click=creer_bouton
                ).style(
                    "margin-top: 15px; background-color: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 4px;")

                # Barre de chargement pour suivre l'avancée
                chargement = ui.spinner("gears", size='lg')
                chargement.set_visibility(False)

                # Label informatif pour la compatibilité de la vidéo
                result_label = ui.label("").style("margin-top: 10px; font-size: 1.25rem;")

            with ui.tab_panel('config'):

                ui.label("Configuration").style("font-size: 1.5rem; font-weight: bold;")

                ui.label("La configuration est pour l'instant gérée sans interface graphique. Celle-ci sera disponible dans de futures mises à jours.")

            with ui.tab_panel('perf'):

                ui.label("Performances").style("font-size: 1.5rem; font-weight: bold;")



    ui.run(title="ShortGen Dashboard", favicon="images/fav.png", show=False, reload=platform.system() != 'Windows')



