# language: fr
@regression @smoke
Fonctionnalité: Parcours d'intégration
  Afin de commencer à utiliser l'application
  En tant que nouvel utilisateur
  Je veux m'inscrire, enregistrer mon entreprise et choisir une offre

  Scénario: De l'inscription au tableau de bord avec l'offre d'essai
    Soit je suis sur la page d'inscription
    Quand je m'inscris avec des informations valides
    Et j'enregistre mon entreprise
    Et je choisis l'offre d'essai
    Alors je suis redirigé vers le tableau de bord
