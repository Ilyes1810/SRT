# 🛡️ Rapport de Triage Automatisé SOC
*Généré le : 2026-07-11 16:05:42*

## 📊 Résumé Exécutif
- **Total des alertes traitées :** 50
- **🔴 Critiques :** 11
- **🟠 À surveiller :** 17
- **🟢 Sans suite :** 22

## 🔴 Alertes Critiques (Action Immédiate Requise)
### 🚨 [PC-COM-04] Malware_Blocked
- **Explication client :** Un programme malveillant de type publicitaire a été détecté et bloqué lors d'un téléchargement sur l'ordinateur d'un utilisateur.
- **Action recommandée :** Isoler temporairement l'ordinateur et lancer une analyse antivirus complète pour s'assurer de l'absence d'autres menaces.
- **Détails techniques :** `Processus bloqué : Adware.Win32.Generic dans C:\Users\j.doe\Downloads\setup.exe.`

### 🚨 [SRV-FILE-01] Ransomware_Behavior
- **Explication client :** Un virus de type rançongiciel (ransomware) a été détecté en train de chiffrer et de bloquer rapidement les fichiers du serveur.
- **Action recommandée :** Isoler immédiatement le serveur du réseau pour stopper toute propagation de l'attaque.
- **Détails techniques :** `Chiffrement massif détecté. Processus inconnu (encrypt.exe) a modifié 450 fichiers en 2s.`

### 🚨 [SRV-FILE-01] Process_Killed
- **Explication client :** Notre système de sécurité a réussi à bloquer et à arrêter définitivement le virus qui attaquait le serveur de fichiers.
- **Action recommandée :** Restaurer les fichiers modifiés à partir des sauvegardes et vérifier la sécurité globale du serveur.
- **Détails techniques :** `Processus encrypt.exe terminé de force par la règle comportementale.`

### 🚨 [PC-STAGIAIRE-02] Malicious_IP_Blocked
- **Explication client :** L'ordinateur du stagiaire a tenté de se connecter à un serveur externe pirate connu, mais notre pare-feu a bloqué la connexion.
- **Action recommandée :** Isoler immédiatement cet ordinateur du réseau et procéder à sa désinfection complète.
- **Détails techniques :** `Trafic sortant bloqué vers IP réputée malveillante (192.0.2.199).`

### 🚨 [SRV-DB-02] Privilege_Escalation
- **Explication client :** Une commande d'administration suspecte a été exécutée avec les privilèges maximaux sur votre serveur de base de données, indiquant une possible intrusion.
- **Action recommandée :** Isoler le serveur de base de données et analyser l'origine de cette commande.
- **Détails techniques :** `Exécution suspecte de psexec.exe avec les droits SYSTEM.`

### 🚨 [SRV-DB-02] Credential_Dumping
- **Explication client :** Une tentative de vol de mots de passe a été détectée et bloquée sur le serveur de base de données, indiquant la présence potentielle d'un attaquant sur le réseau.
- **Action recommandée :** Isoler immédiatement le serveur SRV-DB-02 du réseau et lancer une recherche de compromission.
- **Détails techniques :** `Tentative d'accès à la mémoire de lsass.exe bloquée (Mimikatz signature hit).`

### 🚨 [SRV-DB-02] Unusual_Traffic
- **Explication client :** Le serveur de base de données a envoyé un volume anormal de données vers un site internet inconnu, ce qui s'apparente fortement à une fuite de données en cours.
- **Action recommandée :** Bloquer immédiatement tout trafic sortant de ce serveur vers internet et analyser les connexions établies.
- **Détails techniques :** `Trafic sortant inhabituel (450 MB) sur le port 443 vers un domaine inconnu.`

### 🚨 [SRV-BK-MASTER] Backup_Deleted
- **Explication client :** Le catalogue principal de vos sauvegardes a été supprimé manuellement, ce qui empêche toute restauration de vos données en cas d'incident ou d'attaque.
- **Action recommandée :** Isoler immédiatement le serveur de sauvegarde et identifier l'auteur de cette suppression.
- **Détails techniques :** `Alerte critique : Le catalogue de sauvegarde principal a été purgé manuellement.`

### 🚨 [PC-COMPTA-02] Service_Stopped
- **Explication client :** L'antivirus de l'ordinateur du service comptabilité s'est arrêté de manière anormale, ce qui laisse le poste sans protection face aux menaces.
- **Action recommandée :** Isoler immédiatement l'ordinateur du réseau et lancer une analyse de sécurité approfondie.
- **Détails techniques :** `Le service Windows Defender Antivirus a été arrêté de manière inattendue.`

### 🚨 [PC-COM-02] Macro_Execution
- **Explication client :** Un programme suspect a tenté de s'exécuter lors de l'ouverture d'un document Word sur un poste commercial, ce qui s'apparente à une tentative d'infection.
- **Action recommandée :** Isoler le poste de travail du réseau et analyser le document Word suspect.
- **Détails techniques :** `Exécution d'une macro VBA suspecte dans un document Word (facture_octobre.docm).`

### 🚨 [PC-COM-02] Network_Connection_Blocked
- **Explication client :** Un document contenant une macro malveillante a tenté de télécharger un virus sur l'ordinateur. Bien que le téléchargement ait été bloqué, l'ordinateur a exécuté un fichier suspect.
- **Action recommandée :** Isoler immédiatement l'ordinateur du réseau et lancer une analyse antivirus complète.
- **Détails techniques :** `La macro a tenté de télécharger un exécutable depuis hxxp://malicious-test.com/payload.exe.`


## 🟠 Alertes À Surveiller
- **[SRV-MAIL-01]** La sauvegarde du serveur de messagerie a échoué en raison d'un problème technique temporaire. *(Action: Vérifier l'état de santé du service de cliché instantané (VSS) sur ce serveur.)*
- **[FW-MAIN]** Le pare-feu a bloqué une tentative de connexion suspecte provenant d'une zone géographique non autorisée. *(Action: Surveiller si cette adresse IP externe tente d'autres connexions répétées sur le réseau.)*
- **[FW-MAIN]** Une tentative de connexion au réseau à distance a échoué à cause d'un mauvais mot de passe saisi pour l'utilisateur m.smith. *(Action: Contacter l'utilisateur pour confirmer s'il est bien à l'origine de cette erreur de saisie.)*
- **[PC-STAGIAIRE-02]** L'ordinateur d'un stagiaire a été détecté en train de chercher des accès ou des failles sur une partie sécurisée du réseau. *(Action: Contacter le stagiaire ou son responsable pour vérifier s'il s'agit d'une manipulation autorisée.)*
- **[PC-STAGIAIRE-02]** Le même ordinateur de stagiaire continue ses recherches suspectes, cette fois-ci en ciblant le réseau des serveurs de l'entreprise. *(Action: Isoler temporairement l'ordinateur du réseau par mesure de précaution pour mener une enquête.)*
- **[PC-DEV-01]** Une commande technique avancée a été exécutée sur le poste d'un développeur en contournant les règles de sécurité habituelles. *(Action: Confirmer auprès du développeur qu'il est bien à l'origine de cette action pour ses besoins professionnels.)*
- **[FW-MAIN]** Une connexion d'administration réussie a été enregistrée sur le pare-feu principal depuis le réseau interne. *(Action: Vérifier auprès de l'équipe d'administration que cette connexion était bien planifiée et légitime.)*
- **[FW-DMZ]** Des tentatives répétées de connexion forcée sur le compte 'root' ont été bloquées automatiquement par notre système de sécurité. *(Action: S'assurer que l'adresse IP source est temporairement bannie par le pare-feu.)*
- **[FW-DMZ]** La même adresse IP externe a tenté de forcer l'accès au compte 'admin' et a également été bloquée. *(Action: Ajouter définitivement cette adresse IP à la liste noire du pare-feu pour bloquer tout trafic futur.)*
- **[PC-DIR-02]** Une extension de navigateur suspecte a été bloquée sur le poste d'un directeur afin de prévenir tout risque d'espionnage ou de vol de données. *(Action: Inspecter le poste pour vérifier qu'aucun autre composant suspect n'a été installé.)*
- **[NAS-BK-01]** L'espace de stockage de l'équipement de sauvegarde est presque saturé (85%), ce qui pourrait bloquer les prochaines sauvegardes. *(Action: Contacter l'équipe d'infrastructure pour libérer de l'espace ou augmenter la capacité du disque.)*
- **[PC-COMPTA-02]** Le service de l'antivirus Windows Defender a redémarré automatiquement sur le poste de la comptabilité. *(Action: Analyser les journaux d'événements du poste pour s'assurer que ce redémarrage n'est pas dû à une tentative de désactivation malveillante.)*
- **[SRV-ARCHIVE]** Une tâche d'archivage des données est bloquée en attente de ressources, ce qui pourrait retarder la mise à jour de vos archives. *(Action: Vérifier la disponibilité des ressources sur le serveur d'archivage pour débloquer la tâche.)*
- **[FW-MAIN]** Une tentative de connexion avec des identifiants administrateurs a échoué depuis le réseau interne. *(Action: Contacter l'administrateur concerné pour vérifier s'il s'agit d'une erreur de saisie ou d'une tentative d'accès non autorisée.)*
- **[NAS-BK-01]** L'espace de stockage dédié à vos sauvegardes est presque plein, ce qui risque de bloquer les prochaines sauvegardes de vos données. *(Action: Libérer de l'espace ou augmenter la capacité de stockage du NAS de sauvegarde.)*
- **[PC-GUEST-05]** Le logiciel de sécurité d'un ordinateur invité ne communique plus avec notre console de surveillance depuis deux semaines, nous empêchant de vérifier son état de sécurité. *(Action: Vérifier si l'ordinateur est toujours actif et redémarrer l'agent de sécurité si nécessaire.)*
- **[FW-DMZ]** Le pare-feu a détecté un grand nombre de connexions suspectes (attaque par saturation) et a activé ses mécanismes de défense. *(Action: Surveiller l'état des services pour s'assurer qu'ils restent accessibles aux utilisateurs.)*
