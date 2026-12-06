---
title: Configuration du domaine et du SSL
---

Ce guide explique comment connecter un domaine personnalisé à votre magasin Spwig et configurer des certificats SSL pour un accès HTTPS sécurisé. Vous pouvez configurer un domaine pendant l'installation ou y ajouter un domaine ultérieurement.

> **Qui peut modifier ceci** : Les paramètres de domaine et de SSL contrôlent l'adresse web de votre magasin et son certificat de sécurité, donc seuls les comptes d'administrateur (propriétaire du magasin) peuvent les gérer. Aucun rôle de personnel ne dispose de droits d'accès, et les membres du personnel ne voient pas l'onglet **Domaine et SSL** dans les paramètres du site.

## Ajout d'un domaine après l'installation

Si vous avez installé Spwig sans domaine (en utilisant l'adresse IP du serveur), vous pouvez y ajouter un domaine à tout moment.

### Étape 1 : Configurer la DNS

Avec votre registre de domaine ou votre fournisseur de DNS :

1. Créez un **enregistrement A** pointant votre domaine (ou sous-domaine) vers l'adresse IP de votre serveur
2. Si vous utilisez un sous-domaine comme `shop.example.com`, créez l'enregistrement A pour `shop`
3. Attendez la propagation DNS — cela prend généralement 5 à 60 minutes

Vérifiez que l'enregistrement DNS fonctionne :

```bash

dig +short shop.example.com
```

Cela devrait retourner l'adresse IP de votre serveur.

### Étape 2 : Exécuter le script de configuration du domaine

Connectez-vous en SSH sur votre serveur et accédez au répertoire d'installation de Spwig :

```bash

./configure-domain.sh
```

Le script effectue les étapes suivantes :

1. Demande votre nom de domaine
2. Vérifie que le DNS pointe vers votre serveur
3. Met à jour la configuration du magasin
4. Obtient un certificat SSL gratuit via Let's Encrypt
5. Configure le serveur web pour utiliser HTTPS
6. Redémarre les services concernés

Votre magasin est désormais accessible à l'adresse `https://votredomaine.com`.

### Étape 3 : Mettre à jour les paramètres du magasin

Après avoir ajouté un domaine, connectez-vous à votre panneau d'administration et rendez-vous sur **Paramètres du magasin**. Vérifiez que **L'URL du magasin** correspond à votre nouveau domaine. Cela garantit que les e-mails, les factures et les liens utilisent l'adresse correcte.

## Certificats SSL

### SSL automatique (Let's Encrypt)

En **mode autonome**, l'installateur obtient automatiquement un certificat SSL gratuit via Let's Encrypt. Ces certificats :

- Sont reconnus par tous les navigateurs majeurs
- Sont valables pendant 90 jours
- Se renouvellent automatiquement — une vérification de renouvellement s'exécute quotidiennement, et les certificats sont renouvelés lorsqu'ils ont moins de 30 jours restants
- Couvrent votre domaine exact (par exemple, `shop.example.com`)

Vous n'avez pas besoin de gérer manuellement le renouvellement.

### Certificats auto-signés

Dans certains cas, Spwig utilise un certificat auto-signé au lieu d'un certificat de tiers de confiance :

- **Mode local** (développement/test)
- Lorsque Let's Encrypt ne parvient pas à joindre votre serveur (pare-feu bloquant le port 80, DNS non encore propagé)
- Lorsqu'aucun domaine n'est configuré (accès uniquement par IP)

Les certificats auto-signés cryptent le trafic, mais ne sont pas reconnus par les navigateurs — les visiteurs verront un avertissement de sécurité. Cela est acceptable pour les tests, mais ne doit pas être utilisé en production.

### Mode coté (Sidecar) SSL

En **mode coté**, votre serveur web existant (Apache, Nginx, Caddy, etc.) gère la fin de la connexion SSL. Spwig fonctionne sur un port HTTP derrière votre proxy. Configurez le SSL sur votre serveur web principal comme d'habitude.

L'installateur génère un bloc de configuration de proxy que vous pouvez ajouter à votre serveur web. Pour Nginx, cela ressemble à ceci :

```nginx

location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Changement de domaine

Pour passer à un autre domaine :

1. Configurez le DNS pour le nouveau domaine (A record pointant vers votre serveur)
2. Exécutez à nouveau `./configure-domain.sh` avec le nouveau domaine
3. Le script met à jour toutes les configurations, obtient un nouveau certificat et redémarre les services
4. Mettez à jour **Paramètres du magasin** dans le panneau d'administration avec l'URL nouvelle

Votre ancien domaine ne fonctionnera plus une fois la configuration mise à jour.

## Dépannage

### "Validation DNS échouée"

Le script configure-domaine vérifie que votre domaine pointe vers votre serveur avant de demander un certificat. Si cette vérification échoue :

- Vérifiez que l'enregistrement A est correct avec `dig +short yourdomain.com`
- Attendez quelques minutes supplémentaires pour la propagation DNS
- Vérifiez que vous configurez le domaine ou sous-domaine exact (et non un joker)

### « Let's Encrypt rate limit reached »

Let's Encrypt limite les demandes de certificat à 5 par domaine et par semaine. Si vous atteignez cette limite :

- Attendez 7 jours avant de réessayer
- Utilisez un sous-domaine différent dans l'intervalle
- La boutique reste accessible via HTTP ou avec un certificat auto-signé pendant l'attente

### « Port 80 is not reachable »

Let's Encrypt doit se connecter à votre serveur sur le port 80 pour vérifier la propriété du domaine. Assurez-vous que :

- Votre pare-feu autorise le trafic TCP entrant sur le port 80
- Aucune autre application ne bloque le port 80
- Le groupe de sécurité ou le pare-feu réseau de votre fournisseur cloud autorise le port 80

### Échecs de renouvellement du certificat

Si le renouvellement automatique échoue, le certificat expirera après 90 jours. Pour renouveler manuellement :

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Consultez le journal de renouvellement pour plus de détails en cas d'échec. La cause la plus courante est le blocage du port 80 par une modification du pare-feu après l'installation initiale.