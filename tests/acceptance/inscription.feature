# language: fr
@regression
Fonctionnalité: Inscription d'un utilisateur
  Afin d'accéder à l'application
  En tant que futur utilisateur
  Je veux créer un compte avec des informations valides

  Contexte:
    Soit je suis sur la page d'inscription

  @smoke
  Scénario: Inscription avec des informations valides
    Quand je m'inscris avec des informations valides
    Alors je suis invité à enregistrer mon entreprise

  @negative
  Plan du scénario: Longueur du mot de passe (valeurs limites)
    Quand je m'inscris avec un mot de passe de <longueur> caractères
    Alors l'inscription est <verdict>

    Exemples:
      | longueur | verdict  |
      | 1        | refusée  |
      | 7        | refusée  |
      | 8        | acceptée |
      | 9        | acceptée |

  @negative
  Plan du scénario: Champ obligatoire non renseigné
    Quand je m'inscris sans renseigner le champ <champ>
    Alors le message "<message>" est affiché

    Exemples:
      | champ        | message                              |
      | nom          | Le champ Nom est obligatoire.        |
      | prénom       | Le champ Prénom est obligatoire.     |
      | e-mail       | Le champ E-mail est obligatoire.     |
      | mot de passe | Le champ Mot de passe est obligatoire. |

  @negative
  Plan du scénario: Adresse e-mail mal formée
    Quand je m'inscris avec l'adresse e-mail "<adresse>"
    Alors le message "Le champ E-mail doit contenir une adresse e-mail valide." est affiché

    Exemples:
      | adresse           |
      | qa.user@d..c      |
      | qa.user@com       |
      | qa.user.example.com |

  @negative
  Scénario: Confirmation différente du mot de passe
    Quand je m'inscris avec une confirmation différente du mot de passe
    Alors le message "Le champ Confirmation du mot de passe ne correspond pas." est affiché

  @negative
  Scénario: Adresse e-mail déjà utilisée
    Soit un utilisateur inscrit
    Quand je m'inscris avec son adresse e-mail
    Alors le message "L'adresse e-mail est déjà utilisée." est affiché
