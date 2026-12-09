# language: fr
@regression
Fonctionnalité: Connexion
  Afin de retrouver mon espace
  En tant qu'utilisateur inscrit
  Je veux me connecter et arriver à l'étape où je m'étais arrêté

  Contexte:
    Soit je suis sur la page de connexion

  @smoke
  Plan du scénario: La connexion mène à l'étape suivante de l'inscription
    Soit un utilisateur <état>
    Quand je me connecte avec ses identifiants
    Alors je suis redirigé vers <destination>

    Exemples:
      | état                        | destination                       |
      | inscrit                     | l'enregistrement de l'entreprise  |
      | inscrit avec son entreprise | le choix de l'offre               |
      | abonné à l'offre d'essai    | le tableau de bord                |

  @negative
  Scénario: Mot de passe erroné
    Soit un utilisateur inscrit
    Quand je me connecte avec un mot de passe erroné
    Alors le message "Votre compte n'a pas été trouvé. Veuillez réessayer svp" est affiché

  @negative
  Scénario: Compte inconnu
    Quand je me connecte avec un compte inconnu
    Alors le message "Votre compte n'a pas été trouvé. Veuillez réessayer svp" est affiché

  @negative
  Plan du scénario: Champ de connexion non renseigné
    Quand je me connecte sans renseigner le champ <champ>
    Alors le message "<message>" est affiché

    Exemples:
      | champ        | message                                |
      | e-mail       | Le champ E-mail est obligatoire.       |
      | mot de passe | Le champ Mot de passe est obligatoire. |
