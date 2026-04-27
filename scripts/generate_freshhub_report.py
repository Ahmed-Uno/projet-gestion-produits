from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


PROJECT_TITLE = "FreshHub - Gestion des Produits Alimentaires"


def configure_document(document: Document) -> None:
    normal_style = document.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal_style.font.size = Pt(12)

    for section in document.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)


def clear_body(document: Document) -> None:
    body = document._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def set_core_properties(document: Document) -> None:
    props = document.core_properties
    props.title = PROJECT_TITLE
    props.subject = "Rapport de projet de fin d'annee 4IIR"
    props.author = "[Votre nom complet]"


def add_paragraph(
    document: Document,
    text: str,
    style: str | None = None,
    alignment: WD_ALIGN_PARAGRAPH | None = None,
    bold: bool = False,
    italic: bool = False,
    size: int | None = None,
    space_after: int | None = None,
) -> None:
    paragraph = document.add_paragraph(style=style)
    if alignment is not None:
        paragraph.alignment = alignment
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    if size is not None:
        run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    paragraph.paragraph_format.first_line_indent = Cm(0.8)
    paragraph.paragraph_format.space_after = Pt(space_after if space_after is not None else 6)
    paragraph.paragraph_format.line_spacing = 1.5


def add_heading(document: Document, text: str, level: int) -> None:
    heading = document.add_heading(level=level)
    run = heading.add_run(text)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")


def add_bullet_list(document: Document, items: list[str]) -> None:
    for item in items:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.paragraph_format.line_spacing = 1.15
        paragraph.paragraph_format.left_indent = Cm(0.8)
        run = paragraph.add_run(f"- {item}")
        run.font.name = "Times New Roman"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")


def add_table_caption(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.italic = True
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    paragraph.paragraph_format.space_after = Pt(6)


def apply_table_style(table, style_name: str = "Table Grid") -> None:
    try:
        table.style = style_name
    except KeyError:
        return


def add_cover_page(document: Document) -> None:
    add_paragraph(document, "PROJET DE FIN D'ANNEE", alignment=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=18, space_after=0)
    add_paragraph(document, "4eme Annee en Ingenierie Informatique et Reseaux", alignment=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14, space_after=18)
    add_paragraph(document, PROJECT_TITLE, alignment=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=20, space_after=24)
    add_paragraph(document, "Realise par : [Votre nom complet]", alignment=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=6)
    add_paragraph(document, "Tuteur(s) : [A completer]", alignment=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=6)
    add_paragraph(document, "Encadrant pedagogique : [A completer]", alignment=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=6)
    add_paragraph(document, "Au sein de : EMSI Casablanca - Projet academique", alignment=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=6)
    add_paragraph(document, "Annee universitaire : 2025/2026", alignment=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=18)
    document.add_page_break()


def add_preliminary_pages(document: Document) -> None:
    add_heading(document, "Dedicaces", 1)
    add_paragraph(
        document,
        "Nous dedions ce travail a nos parents pour leur soutien constant, leurs encouragements et la confiance qu'ils nous ont toujours accordee. Leur presence a ete une source de motivation tout au long de ce projet.",
    )
    add_paragraph(
        document,
        "Nous pensons egalement a nos proches, a nos amis et a toutes les personnes qui ont cru en nous durant cette annee. Leur appui moral nous a aide a avancer avec plus de serenite et de determination.",
    )
    document.add_page_break()

    add_heading(document, "Remerciements", 1)
    add_paragraph(
        document,
        "Nous adressons nos sincères remerciements a l'ensemble du corps professoral de l'EMSI pour la qualite de la formation dispensee et pour l'accompagnement assure durant notre parcours. Nous remercions en particulier notre encadrant pedagogique pour ses remarques, ses conseils et sa disponibilite tout au long de la realisation de ce projet.",
    )
    add_paragraph(
        document,
        "Nous remercions aussi toutes les personnes qui ont participe, de pres ou de loin, a l'aboutissement de FreshHub, notamment nos camarades pour les echanges techniques et les retours qui nous ont permis d'ameliorer progressivement notre solution.",
    )
    document.add_page_break()

    add_heading(document, "Table des matieres", 1)
    add_bullet_list(
        document,
        [
            "Introduction generale",
            "Chapitre 1 : Presentation du cadre du projet",
            "Chapitre 2 : Specification des besoins",
            "Chapitre 3 : Conception du systeme",
            "Chapitre 4 : Realisation du systeme",
            "Conclusion generale",
            "Bibliographie et netographie",
            "Annexes",
        ],
    )

    add_heading(document, "Liste des figures", 1)
    add_bullet_list(
        document,
        [
            "Figure 1 : Diagramme global des cas d'utilisation de FreshHub",
            "Figure 2 : Diagramme de classes du systeme",
            "Figure 3 : Architecture logique de l'application",
            "Figure 4 : Interface de connexion",
            "Figure 5 : Tableau de bord principal",
            "Figure 6 : Interface de gestion des produits et des lots",
            "Figure 7 : Interface de gestion des fournisseurs et des commandes",
        ],
    )

    add_heading(document, "Liste des tableaux", 1)
    add_bullet_list(
        document,
        [
            "Tableau 1 : Planning previsionnel",
            "Tableau 2 : Description textuelle du cas d'utilisation \"Consommer un produit selon FIFO\"",
            "Tableau 3 : Extrait du dictionnaire de donnees",
            "Tableau 4 : Environnement logiciel de developpement",
        ],
    )
    document.add_page_break()


def add_general_introduction(document: Document) -> None:
    add_heading(document, "Introduction generale", 1)
    add_paragraph(
        document,
        "La gestion des produits alimentaires reste une tache sensible dans tout environnement ou les stocks evoluent rapidement. Entre les dates de peremption a surveiller, les quantites a suivre en temps reel et la coordination avec les fournisseurs, une erreur de gestion peut tres vite entrainer du gaspillage ou une rupture de stock. Dans la pratique, les outils manuels et les feuilles de calcul montrent rapidement leurs limites, surtout lorsqu'il faut prendre des decisions rapides et fiables.",
    )
    add_paragraph(
        document,
        "C'est dans ce contexte que nous avons realise FreshHub, une application web de gestion des produits alimentaires. L'objectif principal de ce projet est de proposer une solution simple, claire et exploitable pour centraliser le suivi des produits, gerer les lots selon la logique FIFO, suivre les alertes de peremption et faciliter la relation avec les fournisseurs. Nous avons voulu construire une application qui ne se limite pas a enregistrer des donnees, mais qui aide reellement a mieux piloter le stock au quotidien.",
    )
    add_paragraph(
        document,
        "Le present rapport est structure en quatre chapitres. Le premier chapitre presente le cadre du projet, la problematique et la solution retenue. Le deuxieme chapitre est consacre a l'analyse et a la specification des besoins fonctionnels et non fonctionnels. Le troisieme chapitre detaille la conception du systeme sur le plan fonctionnel, structurel et architectural. Enfin, le quatrieme chapitre presente la realisation technique de l'application, les choix technologiques effectues ainsi que les principales interfaces obtenues.",
    )
    document.add_page_break()


def add_chapter_one(document: Document) -> None:
    add_heading(document, "Chapitre 1 : Presentation du cadre du projet", 1)
    add_heading(document, "Introduction", 2)
    add_paragraph(
        document,
        "Dans ce premier chapitre, nous presentons le contexte dans lequel s'inscrit FreshHub, la situation qui a motive le sujet ainsi que la demarche adoptee pour organiser le travail. Il s'agit de poser clairement le probleme de depart avant d'aborder les aspects techniques.",
    )

    add_heading(document, "Cadre general du projet", 2)
    add_paragraph(
        document,
        "FreshHub a ete realise dans le cadre du projet de fin d'annee de la quatrieme annee en Ingenierie Informatique et Reseaux a l'EMSI. Contrairement a un projet de stage rattache a une entreprise precise, ce travail s'appuie sur une problematique concrete et frequente : la difficulte de gerer efficacement des produits alimentaires qui circulent par lots, qui possedent des dates de peremption et qui doivent etre suivis de facon rigoureuse.",
    )
    add_paragraph(
        document,
        "Le projet s'adresse a un contexte proche de celui d'un magasin alimentaire, d'une petite chaine de restauration ou d'un entrepot de distribution qui souhaite mieux suivre son stock. Nous avons retenu cette thematique parce qu'elle combine des besoins metier clairs, une logique de traçabilite importante et plusieurs contraintes pratiques comme la gestion du FIFO, les alertes de stock faible et les commandes fournisseurs.",
    )

    add_heading(document, "Etude de l'existant", 2)
    add_heading(document, "Description de l'existant", 3)
    add_paragraph(
        document,
        "Dans de nombreuses structures, le suivi des produits alimentaires repose encore sur des cahiers papier, des tableaux Excel ou des echanges informels entre collaborateurs. Les entrees et sorties de stock sont souvent saisies manuellement, les dates de peremption ne sont pas toujours verifiees a temps et les commandes fournisseurs sont preparees de maniere reactive, parfois dans l'urgence.",
    )
    add_paragraph(
        document,
        "Nous retrouvons egalement une faible visibilite sur l'etat reel du stock. Un responsable peut connaitre la quantite globale d'un produit sans pour autant savoir quel lot doit sortir en premier, quel produit arrive a expiration ou quelle categorie de stock mobilise le plus de valeur. Cette absence de vue consolidee rend la gestion plus fragile et augmente le risque d'erreur.",
    )

    add_heading(document, "Critique de l'existant", 3)
    add_paragraph(
        document,
        "L'etude de l'existant fait ressortir plusieurs limites. D'abord, le suivi manuel favorise les oublis, les doubles saisies et les ecarts entre le stock theorique et le stock reel. Ensuite, l'absence de logique FIFO formelle peut conduire a consommer un lot recent avant un lot plus ancien, ce qui augmente le risque de perte. Enfin, la gestion des alertes et des fournisseurs reste peu structuree, ce qui complique l'anticipation des ruptures et la communication avec les partenaires.",
    )
    add_paragraph(
        document,
        "A ces difficultes s'ajoute une lecture insuffisante des indicateurs de pilotage. Sans tableau de bord synthétique, il devient difficile d'identifier rapidement les produits a risque, la valeur du stock disponible ou encore la charge globale du systeme de gestion.",
    )

    add_heading(document, "Solution proposee", 3)
    add_paragraph(
        document,
        "Pour repondre a ces limites, nous avons propose FreshHub, une application web qui centralise les produits, les categories, les lots, les fournisseurs, les commandes, les notifications et les rapports. L'idee n'etait pas de produire une plateforme trop lourde, mais de concevoir une solution claire et fonctionnelle, adaptee a une soutenance academique et proche d'un besoin reel.",
    )
    add_paragraph(
        document,
        "La version retenue de FreshHub s'appuie sur un entrepot principal unique afin de simplifier l'usage et de concentrer les efforts sur la fiabilite du CRUD, la traçabilite des lots, la consommation FIFO, l'affichage des alertes et la qualite de l'interface. Chaque produit dispose d'un prix unitaire, d'un seuil d'alerte et d'un suivi par lot, ce qui permet egalement de visualiser la valeur du stock disponible.",
    )

    add_heading(document, "Choix du modele de developpement", 2)
    add_paragraph(
        document,
        "Pour realiser ce projet, nous avons adopte une demarche iterative inspiree des principes agiles. Ce choix nous a permis d'avancer par fonctionnalites successives : authentification, gestion des produits, gestion des lots, logique FIFO, gestion des fournisseurs, reporting et ajustements de l'interface. Cette organisation a ete plus pertinente qu'un cycle strictement lineaire, car elle nous a permis de corriger rapidement les problemes observes lors des essais.",
    )
    add_paragraph(
        document,
        "Chaque iteration a donne lieu a une verification immediate du resultat, aussi bien sur le plan technique que sur le plan ergonomique. Cette maniere de proceder a ete particulierement utile pour ameliorer les pages CRUD et corriger les comportements reels de l'application dans un environnement local.",
    )

    add_heading(document, "Planning previsionnel", 2)
    add_table_caption(document, "Tableau 1 : Planning previsionnel")
    table = document.add_table(rows=6, cols=7)
    apply_table_style(table)
    planning_data = [
        ["Phase", "Sem. 1-2", "Sem. 3-4", "Sem. 5-6", "Sem. 7-8", "Sem. 9-10", "Sem. 11-12"],
        ["Analyse et cadrage", "X", "X", "", "", "", ""],
        ["Conception UML et BDD", "", "X", "X", "", "", ""],
        ["Developpement backend", "", "", "X", "X", "X", ""],
        ["Developpement frontend", "", "", "", "X", "X", "X"],
        ["Tests, corrections et rapport", "", "", "", "", "X", "X"],
    ]
    for row_index, row_data in enumerate(planning_data):
        for column_index, value in enumerate(row_data):
            table.rows[row_index].cells[column_index].text = value

    add_heading(document, "Conclusion", 2)
    add_paragraph(
        document,
        "Ce premier chapitre nous a permis de situer FreshHub dans son cadre academique et de justifier l'interet de la solution proposee. L'analyse du besoin montre qu'un outil de gestion alimentaire n'est pertinent que s'il combine simplicite d'usage, traçabilite et fiabilite. Dans le chapitre suivant, nous allons detailler plus precisement les besoins auxquels l'application doit repondre.",
    )
    document.add_page_break()


def add_chapter_two(document: Document) -> None:
    add_heading(document, "Chapitre 2 : Specification des besoins", 1)
    add_heading(document, "Introduction", 2)
    add_paragraph(
        document,
        "Dans ce chapitre, nous presentons les besoins auxquels FreshHub doit repondre. L'objectif est de traduire la problematique identifiee precedemment en exigences fonctionnelles et non fonctionnelles suffisamment claires pour guider la conception et la realisation du systeme.",
    )

    add_heading(document, "Besoins fonctionnels", 2)
    add_paragraph(
        document,
        "Les besoins fonctionnels correspondent aux services attendus par les futurs utilisateurs de l'application. Dans notre cas, ils se structurent autour de la gestion du stock, de la traçabilite des lots et du pilotage des alertes.",
    )
    add_bullet_list(
        document,
        [
            "Authentifier les utilisateurs et distinguer les roles administrateur et collaborateur.",
            "Gerer les categories, les produits, les prix unitaires et les seuils d'alerte.",
            "Enregistrer plusieurs lots par produit avec quantite, date d'entree et date d'expiration.",
            "Appliquer une consommation de stock stricte selon la logique FIFO.",
            "Suivre un entrepot principal unique pour simplifier l'exploitation du systeme.",
            "Gerer les fournisseurs ainsi que les commandes de reapprovisionnement.",
            "Afficher les notifications de stock faible et de peremption proche.",
            "Generer des rapports hebdomadaires au format PDF et Excel.",
            "Consulter un tableau de bord avec les principaux indicateurs de stock.",
        ],
    )

    add_heading(document, "Besoins non fonctionnels", 2)
    add_paragraph(
        document,
        "En plus des fonctionnalites metier, FreshHub doit respecter plusieurs exigences de qualite. Ces besoins ont une influence directe sur l'ergonomie, la securite, la maintenabilite et la performance de l'application.",
    )
    add_bullet_list(
        document,
        [
            "Fournir une interface web responsive, lisible et simple a prendre en main.",
            "Garantir une securisation minimale de l'acces avec authentification et controle des roles.",
            "Assurer une bonne organisation du code afin de faciliter les evolutions futures.",
            "Permettre une execution fluide sur un environnement local de demonstration.",
            "Conserver une architecture compatible avec une montee en charge ulterieure.",
            "Limiter les erreurs de saisie grace a des validations front-end et back-end.",
        ],
    )

    add_heading(document, "Presentation des acteurs", 2)
    add_paragraph(
        document,
        "L'application met principalement en jeu trois acteurs. L'administrateur dispose des droits complets sur la gestion du systeme, des utilisateurs et des donnees. Le collaborateur intervient surtout dans la consultation, la saisie et le suivi operationnel du stock. Le fournisseur constitue un acteur externe, puisqu'il recoit les commandes et participe au reapprovisionnement des produits.",
    )

    add_heading(document, "Description des cas d'utilisation", 2)
    add_paragraph(
        document,
        "Les cas d'utilisation les plus importants de FreshHub sont l'authentification, la gestion des produits, l'ajout des lots, la consommation FIFO, la gestion des fournisseurs, la preparation des commandes et la generation des rapports. Parmi ces cas, la consommation FIFO reste centrale, car elle traduit la regle metier la plus sensible du projet.",
    )

    add_table_caption(document, 'Tableau 2 : Description textuelle du cas d\'utilisation "Consommer un produit selon FIFO"')
    use_case = document.add_table(rows=7, cols=2)
    apply_table_style(use_case)
    use_case_data = [
        ["Cas n°", "UC-05"],
        ["Acteur(s)", "Administrateur, Collaborateur"],
        ["Objectif", "Sortir une quantite de stock en respectant l'ordre des lots les plus anciens."],
        ["Pre-condition(s)", "L'utilisateur est authentifie et le produit dispose d'un stock disponible."],
        ["Post-condition(s)", "Le stock du produit est mis a jour et un mouvement de stock est enregistre."],
        ["Scenario nominal", "L'utilisateur choisit un produit, saisit la quantite a consommer, valide l'operation et le systeme affecte automatiquement les lots selon leur date d'entree."],
        ["Scenario alternatif", "Si la quantite demandee est superieure au stock disponible, le systeme refuse l'operation et affiche un message d'erreur."],
    ]
    for row_index, row_data in enumerate(use_case_data):
        use_case.rows[row_index].cells[0].text = row_data[0]
        use_case.rows[row_index].cells[1].text = row_data[1]

    add_heading(document, "Diagramme global des cas d'utilisation", 2)
    add_paragraph(
        document,
        "Le diagramme global des cas d'utilisation devra illustrer les interactions entre les acteurs et les grands services de FreshHub. Il mettra en avant l'authentification, la gestion des produits, la gestion des lots, la consultation du tableau de bord, la gestion des fournisseurs, les commandes et la generation des rapports.",
        italic=True,
    )

    add_heading(document, "Conclusion", 2)
    add_paragraph(
        document,
        "La specification des besoins nous a permis de cadrer clairement le contenu fonctionnel de FreshHub. Elle montre que le projet ne se limite pas a un simple catalogue de produits, mais qu'il couvre tout un cycle de gestion : suivi, consommation, alerte, commande et reporting. Le chapitre suivant presente la facon dont nous avons traduit ces besoins sur le plan conceptuel et architectural.",
    )
    document.add_page_break()


def add_chapter_three(document: Document) -> None:
    add_heading(document, "Chapitre 3 : Conception du systeme", 1)
    add_heading(document, "Introduction", 2)
    add_paragraph(
        document,
        "Dans ce chapitre, nous exposons la conception retenue pour FreshHub. Il s'agit de montrer comment les besoins precedemment identifies ont ete transformes en une solution structuree, coherent e et realisable. Nous presentons d'abord la vue dynamique du systeme, puis sa vue statique et enfin son architecture generale.",
    )

    add_heading(document, "Modelisation dynamique", 2)
    add_heading(document, "Principaux scenarios", 3)
    add_paragraph(
        document,
        "Plusieurs scenarios structurent le fonctionnement de FreshHub. Le premier concerne l'authentification d'un utilisateur via une session basee sur des jetons JWT. Le deuxieme scenario porte sur l'ajout d'un produit et l'association de ses caracteristiques metier, comme la categorie, le prix unitaire ou les fournisseurs. Le troisieme scenario, qui constitue le coeur du projet, concerne la consommation FIFO d'un produit a partir de ses lots existants.",
    )
    add_paragraph(
        document,
        "A ces scenarios s'ajoutent la creation d'une commande fournisseur et la generation de rapports hebdomadaires. D'un point de vue fonctionnel, ces interactions montrent que les modules du systeme sont lies entre eux : la baisse du stock peut conduire a une alerte, l'alerte peut amener une commande, et les mouvements de stock alimentent ensuite le reporting.",
    )

    add_heading(document, "Modelisation statique", 2)
    add_heading(document, "Diagramme de classes", 3)
    add_paragraph(
        document,
        "La structure statique de FreshHub repose sur plusieurs entites principales. L'entite User permet de gerer l'authentification et les roles. L'entite Category classe les produits par famille. L'entite Product regroupe les informations generales sur un article, tandis que l'entite Lot permet de suivre ce produit par quantites, dates d'entree et dates de peremption. Le systeme comprend egalement Warehouse, Supplier, Order, Notification, Report et StockMovement.",
    )
    add_paragraph(
        document,
        "Le choix d'un entrepot principal unique a simplifie la modelisation sans remettre en cause la logique metier principale. Cette orientation a permis de concentrer la complexite sur la traçabilite des lots et sur la fiabilite des operations CRUD, qui restent les points les plus visibles pour l'utilisateur final.",
    )

    add_heading(document, "Modele relationnel", 2)
    add_paragraph(
        document,
        "Le modele relationnel decoule directement du diagramme de classes. Chaque produit appartient a une categorie, chaque lot reference un produit et un entrepot, chaque commande est liee a un fournisseur et a un produit, et chaque notification peut pointer vers un produit, un lot ou une commande selon son contexte. Les cles etrangeres assurent la coherence des donnees, tandis que certaines contraintes comme l'unicite d'un code de lot ou d'un numero de commande garantissent la traçabilite du systeme.",
    )

    add_heading(document, "Dictionnaire de donnees", 2)
    add_table_caption(document, "Tableau 3 : Extrait du dictionnaire de donnees")
    dictionary = document.add_table(rows=6, cols=9)
    apply_table_style(dictionary)
    dictionary_rows = [
        ["Nom de la colonne", "Type", "Taille", "Obligatoire", "Valeur par defaut", "Valeurs autorisees", "Cle primaire", "Cle etrangere", "Table"],
        ["name", "VARCHAR", "150", "Oui", "-", "Texte", "Non", "Oui -> category_id", "Product"],
        ["unit_price", "DECIMAL", "10,2", "Oui", "0", "Valeur >= 0", "Non", "Non", "Product"],
        ["quantity", "DECIMAL", "10,2", "Oui", "-", "Valeur > 0", "Non", "Oui -> product_id", "Lot"],
        ["expiration_date", "DATETIME", "-", "Oui", "-", "Date > entry_date", "Non", "Non", "Lot"],
        ["status", "VARCHAR", "20", "Oui", "DRAFT", "DRAFT/SENT/CONFIRMED/RECEIVED/CANCELLED", "Non", "Non", "Order"],
    ]
    for row_index, row_data in enumerate(dictionary_rows):
        for column_index, value in enumerate(row_data):
            dictionary.rows[row_index].cells[column_index].text = value

    add_heading(document, "Architecture de l'application", 2)
    add_heading(document, "Architecture logicielle", 3)
    add_paragraph(
        document,
        "FreshHub adopte une architecture web en trois couches. Le frontend, realise en HTML5, CSS3, Bootstrap 5 et JavaScript, assure l'affichage et l'interaction avec l'utilisateur. Le backend, developpe en Django et Django REST Framework, centralise les regles metier, la securite et les API. Enfin, la couche de persistance est assuree par la base de donnees relationnelle, avec une configuration locale simplifiee et une compatibilite avec des environnements plus classiques comme MySQL.",
    )
    add_heading(document, "Architecture materielle", 3)
    add_paragraph(
        document,
        "Sur le plan materiel, l'application peut fonctionner sur une machine de developpement unique pour la demonstration, avec un navigateur moderne pour l'acces utilisateur. Dans une version plus complete, le serveur web, la base de donnees et les services asynchrones peuvent etre deployes sur des noeuds distincts afin d'ameliorer l'isolation et la scalabilite du systeme.",
    )

    add_heading(document, "Conclusion", 2)
    add_paragraph(
        document,
        "La conception de FreshHub a cherche un equilibre entre clarte, modularite et adequation avec les besoins du projet. En structurant proprement les entites, les relations et les scenarios d'interaction, nous avons prepare un cadre solide pour la phase de realisation. Le chapitre suivant presente justement la mise en oeuvre concrete de cette conception.",
    )
    document.add_page_break()


def add_chapter_four(document: Document) -> None:
    add_heading(document, "Chapitre 4 : Realisation du systeme", 1)
    add_heading(document, "Introduction", 2)
    add_paragraph(
        document,
        "Ce chapitre presente la mise en oeuvre technique de FreshHub. Nous y decrivons l'environnement utilise pour le developpement, les outils retenus ainsi que les principales interfaces realisees. L'objectif est de montrer comment la conception precedente a ete transformee en une application web exploitable.",
    )

    add_heading(document, "Environnement de developpement", 2)
    add_heading(document, "Environnement materiel", 3)
    add_paragraph(
        document,
        "La realisation du projet a ete effectuee sur un poste de developpement personnel sous Windows avec un environnement Python local, un navigateur web moderne et un editeur de code adapte au developpement full-stack. Ce choix a permis de travailler rapidement, de tester l'application en local et de corriger les comportements observes au fil des iterations.",
    )

    add_heading(document, "Environnement logiciel", 3)
    add_table_caption(document, "Tableau 4 : Environnement logiciel de developpement")
    software = document.add_table(rows=8, cols=3)
    apply_table_style(software)
    software_rows = [
        ["Outil", "Version / famille", "Role dans le projet"],
        ["Python", "3.x", "Langage principal du backend"],
        ["Django", "Framework web", "Structure generale de l'application"],
        ["Django REST Framework", "Extension API", "Creation des endpoints REST"],
        ["Bootstrap 5", "Framework CSS", "Mise en page et composants UI"],
        ["JavaScript ES6 + Fetch API", "Frontend", "Interactions dynamiques et appels AJAX"],
        ["ReportLab / openpyxl", "Bibliotheques Python", "Generation des rapports PDF et Excel"],
        ["SQLite / compatibilite MySQL", "Base de donnees", "Stockage et demonstration locale"],
    ]
    for row_index, row_data in enumerate(software_rows):
        for column_index, value in enumerate(row_data):
            software.rows[row_index].cells[column_index].text = value

    add_heading(document, "Principes de realisation", 2)
    add_paragraph(
        document,
        "Sur le plan backend, l'application a ete organisee en modules metier distincts : comptes, inventaire, fournisseurs et operations. Cette separation rend le code plus lisible et facilite les evolutions futures. Les API REST exposent les operations CRUD necessaires aux differentes pages de l'application et appliquent les verifications utiles au moment des modifications.",
    )
    add_paragraph(
        document,
        "Sur le plan frontend, nous avons retenu un fonctionnement base sur des templates Django, des composants Bootstrap et des scripts JavaScript dedies a chaque page. Ce choix nous a permis d'obtenir une interface claire tout en conservant une architecture simple a maintenir. Une attention particuliere a ete portee a l'ergonomie du tableau de bord, des modales de saisie et des retours utilisateurs lors des erreurs de validation.",
    )

    add_heading(document, "Principales fonctionnalites realisees", 2)
    add_bullet_list(
        document,
        [
            "Authentification par nom d'utilisateur et mot de passe avec gestion des roles.",
            "Gestion complete des produits : ajout, consultation, modification et suppression.",
            "Gestion des lots avec dates d'entree, DLC et affectation automatique a l'entrepot principal.",
            "Consommation FIFO en respectant l'ordre des lots les plus anciens.",
            "Gestion des fournisseurs et des commandes de reapprovisionnement.",
            "Affichage des notifications et des indicateurs du tableau de bord.",
            "Generation de rapports PDF et Excel.",
        ],
    )

    add_heading(document, "Principales interfaces graphiques", 2)
    add_heading(document, "Interface de connexion", 3)
    add_paragraph(
        document,
        "La page de connexion constitue le point d'entree de FreshHub. Elle a ete concue pour rester simple, lisible et immediate a prendre en main. L'utilisateur y saisit son nom d'utilisateur et son mot de passe avant d'etre redirige vers son espace de travail selon les droits qui lui sont accordes.",
    )
    add_paragraph(document, "Figure 4 : Interface de connexion", italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    add_heading(document, "Tableau de bord", 3)
    add_paragraph(
        document,
        "Le tableau de bord centralise les indicateurs utiles a la prise de decision. Il affiche notamment le nombre de produits, les alertes de stock faible, les produits a expiration proche ainsi que des vues de synthese sur la repartition et l'evolution du stock. Cette page joue un role important, car elle donne une vision rapide de la situation sans obliger l'utilisateur a parcourir tous les modules.",
    )
    add_paragraph(document, "Figure 5 : Tableau de bord principal", italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    add_heading(document, "Gestion des produits et des lots", 3)
    add_paragraph(
        document,
        "La page Produits regroupe le catalogue des articles, leurs prix unitaires, leurs seuils d'alerte et leurs lots associes. Nous y avons ajoute des formulaires modaux pour faciliter les operations CRUD et une vue plus directe des informations de stock. Cette page reste au coeur du projet, car elle articule la majorite des regles metier.",
    )
    add_paragraph(document, "Figure 6 : Interface de gestion des produits et des lots", italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    add_heading(document, "Gestion des fournisseurs", 3)
    add_paragraph(
        document,
        "La page Fournisseurs permet de gerer les partenaires de reapprovisionnement ainsi que les commandes qui leur sont adressees. L'utilisateur peut ajouter un fournisseur, le modifier, enregistrer une commande et suivre son statut. Cette interface nous a permis de lier la gestion du stock a une logique plus complete de reapprovisionnement.",
    )
    add_paragraph(document, "Figure 7 : Interface de gestion des fournisseurs et des commandes", italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    add_heading(document, "Gestion des utilisateurs et rapports", 3)
    add_paragraph(
        document,
        "Deux autres espaces viennent completer la solution : la page Utilisateurs, reservee a l'administration, et la page Rapports, qui permet de generer les sorties PDF et Excel. Ensemble, ces pages donnent a l'application une dimension plus complete et plus proche d'un produit exploitable au-dela d'un simple prototype visuel.",
    )

    add_heading(document, "Tests et validation", 2)
    add_paragraph(
        document,
        "La validation du projet a repose sur des essais fonctionnels et sur des tests plus cibles. Nous avons verifie le comportement du CRUD sur les utilisateurs, les produits, les lots, les fournisseurs et les commandes. Nous avons egalement confirme la logique FIFO sur la consommation des produits, la protection des pages par role et la generation des rapports. Les tests ont aussi permis d'identifier plusieurs points d'interface a corriger afin d'ameliorer la fiabilite reelle de l'application dans un environnement local.",
    )

    add_heading(document, "Conclusion", 2)
    add_paragraph(
        document,
        "La phase de realisation nous a permis de transformer les besoins et la conception en une application web coherente et demonstrable. Les choix technologiques effectues ont rendu possible une integration simple entre la couche metier, l'interface et le reporting. Le resultat obtenu reste evolutif et constitue une base solide pour des ameliorations futures.",
    )
    document.add_page_break()


def add_general_conclusion(document: Document) -> None:
    add_heading(document, "Conclusion generale", 1)
    add_paragraph(
        document,
        "A travers ce projet, nous avons cherche a repondre a une problematique concrete : mieux gerer les produits alimentaires afin de limiter les pertes, mieux suivre les lots et faciliter les decisions de reapprovisionnement. FreshHub nous a permis de mettre en pratique plusieurs notions importantes de notre formation, notamment la modelisation des besoins, la conception d'une base de donnees, la structuration d'une application web et la mise en place d'interfaces orientees utilisateur.",
    )
    add_paragraph(
        document,
        "Le resultat obtenu est une application web fonctionnelle qui propose un tableau de bord, des operations CRUD completes, une logique FIFO appliquee aux lots, une gestion des fournisseurs et un module de reporting. Au-dela du produit final, ce projet nous a surtout appris a travailler de maniere iterative, a corriger les ecarts entre le comportement attendu et le comportement reel, et a garder un lien constant entre le besoin metier et la solution technique.",
    )
    add_paragraph(
        document,
        "Comme tout projet academique, FreshHub reste perfectible. Parmi les evolutions envisageables, nous pouvons citer l'activation systematique des traitements asynchrones pour les alertes, l'ajout de la lecture de codes-barres, la prediction des ruptures par analyse de consommation et, a plus long terme, la gestion multi-entrepots. Ces perspectives montrent que le projet peut naturellement evoluer vers une solution encore plus complete et plus proche d'un contexte professionnel reel.",
    )
    document.add_page_break()


def add_references(document: Document) -> None:
    add_heading(document, "Bibliographie et netographie", 1)
    add_heading(document, "Bibliographie", 2)
    add_bullet_list(
        document,
        [
            "[1] Pascal Roques, UML 2 par la pratique, Eyrolles, 5eme edition.",
            "[2] Martin Fowler, UML Distilled, Addison-Wesley.",
            "[3] Documentation officielle Django, architecture et developpement web.",
            "[4] Documentation officielle Django REST Framework, conception d'API REST.",
        ],
    )

    add_heading(document, "Netographie", 2)
    add_bullet_list(
        document,
        [
            "[1] https://docs.djangoproject.com/ - reference principale pour le framework Django.",
            "[2] https://www.django-rest-framework.org/ - reference pour les API REST et l'authentification.",
            "[3] https://getbootstrap.com/ - documentation de l'interface Bootstrap 5.",
            "[4] https://docs.celeryq.dev/ - documentation sur les taches asynchrones et la planification.",
            "[5] https://www.reportlab.com/docs/ - reference pour la generation des rapports PDF.",
        ],
    )
    document.add_page_break()


def add_appendices(document: Document) -> None:
    add_heading(document, "Annexes", 1)
    add_heading(document, "Annexe A : Endpoints principaux", 2)
    add_bullet_list(
        document,
        [
            "/api/auth/ pour l'authentification et la gestion des utilisateurs.",
            "/api/products/ pour le catalogue produits et la consommation FIFO.",
            "/api/lots/ pour la gestion des lots et des dates de peremption.",
            "/api/suppliers/ et /api/orders/ pour les fournisseurs et les commandes.",
            "/api/notifications/ pour les alertes.",
            "/api/reports/ pour la generation et le suivi des rapports.",
        ],
    )

    add_heading(document, "Annexe B : Organisation du projet", 2)
    add_bullet_list(
        document,
        [
            "apps/accounts : authentification, roles et gestion des utilisateurs.",
            "apps/inventory : categories, produits, lots, stock et FIFO.",
            "apps/suppliers : fournisseurs et commandes.",
            "apps/operations : notifications, rapports et taches planifiees.",
            "templates et static : interface utilisateur, pages Bootstrap et scripts JavaScript.",
        ],
    )


def build_report(template_path: Path, output_path: Path) -> Path:
    document = Document(str(template_path))
    clear_body(document)
    configure_document(document)
    set_core_properties(document)

    add_cover_page(document)
    add_preliminary_pages(document)
    add_general_introduction(document)
    add_chapter_one(document)
    add_chapter_two(document)
    add_chapter_three(document)
    add_chapter_four(document)
    add_general_conclusion(document)
    add_references(document)
    add_appendices(document)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output_path))
    return output_path


def find_template(explicit_path: str | None) -> Path:
    if explicit_path:
        return Path(explicit_path)

    search_roots = [
        Path.cwd(),
        Path.cwd().parent,
        Path(r"C:/Users/gaxta/OneDrive/Desktop/emsi-s6/pfa"),
    ]
    for root in search_roots:
        if not root.exists():
            continue
        matches = list(root.glob("PROJET DE FIN*.docx"))
        if matches:
            return matches[0]
    raise FileNotFoundError("Impossible de trouver le modele .docx.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", help="Chemin du modele .docx")
    parser.add_argument("--output", help="Chemin de sortie du rapport .docx")
    args = parser.parse_args()

    template_path = find_template(args.template)
    output_path = Path(args.output) if args.output else Path.cwd() / "Rapport_FreshHub_4IIR.docx"
    report_path = build_report(template_path, output_path)
    print(report_path)


if __name__ == "__main__":
    main()
