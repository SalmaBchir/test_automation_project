# language: fr
@regression @security
Fonctionnalité: Contrôle d'accès
  Afin de protéger les données de mon entreprise
  En tant que responsable de l'application
  Je veux que les pages privées exigent une connexion

  @smoke
  Plan du scénario: Un visiteur non connecté est renvoyé vers la connexion
    Quand j'ouvre la page <page> sans être connecté
    Alors je suis redirigé vers la page de connexion

    Exemples:
      | page                      |
      | /dashboard                |
      | /profil                   |
      | /historiques              |
      | /change-forfait           |
      | /register/company         |

  Scénario: Après la déconnexion, le bouton Retour ne montre pas la page privée
    Soit je suis connecté en tant qu'utilisateur abonné
    Quand je me déconnecte
    Et je reviens à la page précédente
    Alors je suis redirigé vers la page de connexion
