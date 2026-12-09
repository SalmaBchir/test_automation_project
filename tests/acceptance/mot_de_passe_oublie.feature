# language: fr
@regression
Fonctionnalité: Mot de passe oublié
  Afin de retrouver l'accès à mon compte
  En tant qu'utilisateur qui a oublié son mot de passe
  Je veux recevoir un lien pour en choisir un nouveau

  Contexte:
    Soit je suis sur la page du mot de passe oublié

  @negative
  Scénario: Demande pour une adresse inconnue
    Quand je demande un lien pour une adresse inconnue
    Alors le message "Le champ E-mail sélectionné est invalide." est affiché

  @negative
  Scénario: Demande sans adresse
    Quand je demande un lien sans renseigner l'adresse
    Alors le message "Le champ E-mail est obligatoire." est affiché

  @smoke @mailbox
  Scénario: Réinitialisation complète du mot de passe
    Soit un utilisateur inscrit avec une adresse de test
    Quand je demande un lien pour son adresse
    Et j'ouvre le lien reçu par e-mail
    Et je choisis un nouveau mot de passe
    Alors je peux me connecter avec le nouveau mot de passe
