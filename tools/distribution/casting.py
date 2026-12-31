"""Distribution de Valcorne. Couleurs sRGB, proportions relatives au mannequin."""
from build_personnage_modulaire import presets

def look(palette, style, form, **extras):
    options=dict(presets['Base'])
    options.update(zip(('peau','cheveux','chemise','pantalon','cuir','veste','accent'),palette.split()))
    options.update(zip(('coiffure','tenue'),style))
    options.update(zip(('tete','largeur_visage','corpulence','nez','sourcils','sourire'),form))
    options.update(extras)
    return options

cast={
 'archiviste':look('F5C69A 73462D FFF4DF 333444 553427 587890 65879D',(1,1),(1.,.96,.97,.79,.07,-.24),lunettes=True),
 'correcteur':look('161923 151821 888887 262931 22232B 525660 30343A',(0,1),(.95,.98,1.,.8,0.,0.)),
 'gardien':look('E4B38C 635F5D F5E2BE 463D39 392F29 606D73 302F30',(1,1),(.94,.94,.93,1.,-.24,-.63),rides=True,tempes=True,iris='575339'),
 'general':look('E7AE85 D4CFBF 707548 606637 27242A 6B7042 C03230',(0,1),(.94,1.10,1.16,1.02,.32,-.7),rides=True,moustache=True,tempes=True),
 'ministre':dict(presets['Ministre'],sourire=.66,sourcils=.31),
 'directeur':look('E9B48C 523626 FFF4DA 51392C 512D20 674939 3F2B24',(3,1),(.99,.97,1.,.94,.27,-.55),lunettes=True,rides=True),
 'vigile':look('EBB78C 44372F B2D1E2 31394A 322B27 2C3548 E2AF42',(0,0),(.93,.96,.96,.92,-.13,-.54),rides=True),
 'boulanger':None,
 'claire_moreau':look('915437 34201C 442F35 3E3036 37232B 92354B C35B61',(0,2),(.91,.90,.86,.66,.11,.48),iris='502E24'),
 'medecin':look('F3C69F E4E2D9 E9E1D2 504440 75482C F9F7EE 695341',(3,1),(.9,.95,.93,.87,-.08,.87),lunettes=True,rides=True,tempes=True),
 'epicier':look('DCA076 342622 F3E3C5 4D4335 62391F 5B4839 775437',(3,0),(.94,.98,1.05,.95,.11,.5),moustache=True),
 'voyageuse':dict(presets['Archiviste'],peau='BA7650',tete=.91,taille=1.,sourire=.76),
 'leo_marchand':look('D09270 34241F 364966 242D40 26262A 263753 E5B457',(0,0),(.91,1.06,1.11,1.,.10,.51)),
 'etudiant':look('925237 32201B E2CBA5 4D6682 F3EEE1 BA7C43 B56445',(0,1),(.92,.93,.9,.82,.02,.26)),
 'base':dict(presets['Base']),
}
# Les identifiants de scénario sont distincts des noms historiques de fichiers.
npc={'general_vane':'general','ministre_delcour':'ministre','correcteur_vermeer':'correcteur'}

