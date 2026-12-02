# dessons_anima

**[Essayer en ligne → neoyume.github.io/dessons_anima](https://neoyume.github.io/dessons_anima/)**

Anime en live sur une vidéo : lance la lecture et dessine au Pencil (ou à la souris). Chaque trait est posé au moment exact où tu le traces, et il revient à chaque replay. Ralentis la vidéo pour tracer plus précisément, mets en pause pour dessiner sur une image précise, et exporte le résultat en vidéo ou en séquence PNG.

Un outil de la famille [Dessons](https://github.com/neoyume/dessons), par [neoyume](https://github.com/neoyume), dont il reprend la direction artistique : palette teal et vert néon, police pixel DotGothic16, palette de couleurs `NY_` et disposition du mode Dessin.

Tout tourne dans le navigateur : aucun serveur, aucune dépendance, la vidéo ne quitte jamais ta machine.

## Utiliser

- **En ligne** : ouvre [la page](https://neoyume.github.io/dessons_anima/), sur ordinateur ou sur iPad.
- **En local** : double-clique sur `index.html`. Ou lance un petit serveur dans le dossier :
  ```bash
  python3 -m http.server 8000
  ```
  puis ouvre `http://localhost:8000`.

Garde le dossier `fonts/` à côté de `index.html` : la police est servie depuis là.

## Fonctionnement

- **Outils** (colonne de gauche) : **Plume**, **Néon** (trait lumineux) et **Gomme**, qui efface les traits visibles à l'image courante.
- **Trait** : taille, opacité, lissage du geste, pression du Pencil.
- **Durée de vie** : combien d'images un trait reste à l'écran après avoir été tracé (de 1 à 96 images), jusqu'à la fin de la vidéo, ou sur toute la vidéo. Options :
  - *Effacement progressif* : la queue du trait disparaît dans l'ordre du tracé, comme un trait qui se dessine et s'efface en même temps ;
  - *Fondu de sortie* : le trait s'estompe sur sa durée ;
  - *Tracé progressif* : au replay, le trait se redessine à la vitesse de ton geste.
- **Couleur** (panneau de droite) : les 36 couleurs `NY_` de Dessons, ou une couleur perso.
- **Affichage** : *Fantômes* montre tous les traits en transparence, pour se repérer dans l'animation ; *Pencil uniquement* réserve les doigts aux gestes.
- **Timeline** : la bande au-dessus de la barre de lecture montre où vit chaque trait. Vitesse de lecture 0,25× à 1×, boucle, cadence (12 à 60 i/s, détectée automatiquement à la première lecture).
- **Zone** : pour travailler sur un passage (3 à 10 s en général). Le bouton *Zone* ouvre au-dessus de la timeline une vue de toute la vidéo avec un cadre vert : glisse le cadre pour déplacer la zone, ses bords pour la raccourcir ou l'allonger. La timeline ne montre plus que la zone, pour se placer à l'image près, et la lecture reste dedans. Raccourcis *I* / *O* : début / fin de la zone à l'image courante.
- **Boucle** : répète la lecture indéfiniment, la zone si elle est active, sinon toute la vidéo. Sans boucle, la lecture s'arrête à la fin de la zone.
- **Zoom et déplacement** : pince à deux doigts pour zoomer (jusqu'à 800 %), glisse à un doigt pour te déplacer. À la souris ou au trackpad : molette = déplacer, pincement ou ⌘ + molette = zoom, bouton du milieu = déplacer. Le badge en haut à droite de la vidéo indique le zoom ; touche-le pour recentrer. Les traits restent nets à tous les zooms. Si *Pencil uniquement* est coupé (dessin au doigt), poser un deuxième doigt annule le trait commencé et passe en zoom.

Les réglages s'appliquent aux nouveaux traits. Sur grand écran, les réglages du trait sont à gauche de la vidéo et les couleurs à droite ; sur un écran plus étroit, tout passe dans le panneau de droite, qu'on ouvre avec **Réglages**.

### Gestes et raccourcis

| | |
|---|---|
| Tap 1 doigt | lecture / pause |
| Tap 2 doigts | annuler |
| Tap 3 doigts | rétablir |
| Espace | lecture / pause |
| ← → | image précédente / suivante |
| B / N / E | plume / néon / gomme |
| ⌘Z / ⇧⌘Z | annuler / rétablir |
| Pincer / glisser 1 doigt | zoom / déplacer la vue |
| I / O | début / fin de la zone |
| + / − / 0 | zoom avant / arrière / recentrer |

## Enregistrer et exporter

- **Sauvegarde automatique** : les traits sont gardés dans le navigateur pour chaque vidéo. En rouvrant la même vidéo, dessons_anima propose de les restaurer.
- **Projet** → *Enregistrer* : un fichier `.json` avec tous les traits, à recharger plus tard sur la même vidéo. Plus sûr que la sauvegarde du navigateur.
- **Exporter** :
  - *Vidéo + dessins* (`.mp4`, ou `.webm` selon le navigateur), avec le son en option ;
  - *Dessins seuls* : une image PNG transparente par frame, dans un `.zip`, pour After Effects, Dreams, etc. ;
  - *Dessins sur fond vert* (`.mp4`), pour une incrustation chroma key. Évite alors la couleur `NY_melonsoda` : c'est le même vert que le fond, elle disparaîtrait à l'incrustation.

  - *Blender, Grease Pencil* (`.json`) : les traits en vecteurs, à importer dans Blender (voir plus bas). C'est le même fichier que *Projet → Enregistrer*.

Les exports vidéo se font en temps réel : la vidéo est rejouée du début à la fin pendant l'enregistrement, garde l'onglet ouvert.

## Importer dans Blender

Le dossier [`blender/`](blender/) contient un add-on qui transforme un projet dessons_anima en objet **Grease Pencil animé** (Blender 4.3 ou plus récent). Tu dessines sur l'iPad, tu envoies le `.json` sur l'ordinateur (AirDrop, iCloud Drive…), et tu l'importes dans Blender.

**Installer l'add-on** (une seule fois) : dans Blender, *Édition → Préférences → Add-ons*, menu ⌄ en haut à droite → *Install from Disk…*, choisis `blender/dessons_anima_import.py`, puis coche-le.

**Importer** : *Fichier → Importer → dessons_anima (.json)*. Options :
- *Hauteur de l'image* : la taille de la vidéo dans la scène (2 m par défaut) ;
- *Régler la scène* : cadence, résolution, durée, fond transparent et rendu couleur *Standard* d'après le projet ;
- *Ajouter une caméra* : caméra orthographique cadrée sur la vidéo ;
- *Vidéo en fond de caméra* : si la vidéo est dans le même dossier que le `.json`, elle s'affiche derrière les traits dans la vue caméra.

Ce que tu retrouves dans Blender :
- chaque trait garde sa couleur, son opacité et la pression du Pencil (épaisseur point par point) ;
- l'animation est identique à l'appli : durée de vie, fondu, tracé progressif, effacement progressif. Une image clé est créée à chaque image où le dessin change ;
- un matériau par outil et par couleur, par exemple `dessons Plume #E6267A` (un néon en utilise trois : halo, corps, cœur). Pour une texture de brush, passe le *Style* du matériau en *Texture* et choisis une image : le trait garde sa couleur et la texture lui donne son grain (sa transparence sert de masque). Si tu réimportes le projet, les matériaux existants sont réutilisés, tes textures restent.

## Navigateurs

Pensé pour Safari sur iPad avec l'Apple Pencil ; marche aussi dans un navigateur de bureau, à la souris ou à la tablette graphique. Formats vidéo : ceux que lit le navigateur (MP4 / MOV en H.264 partout, WebM sur Chrome et Firefox).

## Licences

Code source disponible sous [PolyForm Noncommercial 1.0.0](LICENSE), comme Dessons : libre pour un usage personnel, l'apprentissage, la recherche ou une association, mais pas pour un usage commercial. Les dessins et vidéos que tu crées avec dessons_anima t'appartiennent entièrement, la licence ne les couvre pas.

La police DotGothic16 est sous [SIL Open Font License](fonts/OFL.txt).
