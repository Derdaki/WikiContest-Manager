"""Simple, auditable message catalog. Arabic is the default."""

LANGS = ("ar", "en", "fr")
STRINGS = """discovered|الصفحات المكتشفة|Discovered|Découvertes
approved|المصادر المعتمدة|Selected sources|Sources sélectionnées
processed|المصادر المعالجة|Processed|Traitées
missing|مصادر مفقودة|Missing|Manquantes
unclassified|غير مصنفة|Unclassified|Non classées
revisions|النسخ المعالجة|Revisions|Versions
history_flags|ملاحظات تاريخية|Historical flags|Alertes historiques
gaps|فجوات السجل|History gaps|Lacunes
unverified|غير محققة|Unverified|Non vérifiées
duplicates|تكرارات|Duplicates|Doublons
issues|مشكلات|Issues|Problèmes
home|الرئيسية|Home|Accueil
about|عن المشروع|About|À propos
guide|دليل المنظّمين|Organizer guide|Guide
privacy|الخصوصية|Privacy|Confidentialité
login|الدخول عبر ويكيميديا|Sign in with Wikimedia|Connexion Wikimedia
logout|خروج|Sign out|Déconnexion
directory|مسابقاتي|My contests|Mes concours
setup|مسابقة جديدة|Create contest|Nouveau concours
name|اسم المسابقة|Contest name|Nom du concours
description|الوصف|Description|Description
homepage|رابط صفحة المسابقة|Contest homepage URL|Adresse du concours
rules|القواعد|Rules|Règles
rules_url|رابط صفحة القواعد|Official rules URL|Adresse du règlement
extra|روابط إضافية، رابط في كل سطر|Additional root URLs, one per line|Autres adresses, une par ligne
language|اللغة|Language|Langue
start|أول يوم|First day|Premier jour
end|آخر يوم مشمول|Last day included|Dernier jour inclus
zone|المنطقة الزمنية|Time zone|Fuseau horaire
cap|الحد الأقصى للصفحات|Page limit|Limite de pages
interval|الفاصل بالدقائق|Interval in minutes|Intervalle en minutes
discover|اكتشاف الصفحات|Discover pages|Explorer les pages
sources|صفحات المصدر|Sources|Sources
overview|نظرة عامة|Overview|Vue générale
people|المشاركون|Participants|Participants
episode|حالات تجاوز الحد|Potential breaches|Dépassements possibles
reservation|الحجوزات|Reservations|Réservations
event|السجل الزمني|Timeline|Chronologie
issue|قائمة المراجعة|Review queue|À vérifier
quality|جودة البيانات|Data quality|Qualité des données
settings|الإدارة|Administration|Administration
notices|الإشعارات|Notifications|Notifications
scores|الترتيب المبدئي|Provisional ranking|Classement provisoire
new|مقالات جديدة|New articles|Nouveaux articles
development|مهام التطوير|Development tasks|Améliorations
registration|التسجيل|Registration|Inscription
submission|المساهمات|Submissions|Contributions
scoring|التنقيط|Scoring|Notation
results|النتائج|Results|Résultats
support|توثيق|Documentation|Documentation
ignored|تجاهل|Ignore|Ignorer
custom|قسم مخصص|Custom section|Section personnalisée
pending|بانتظار التحقق|Pending verification|À vérifier
active|نشط|Active|Actif
completed|مكتمل|Completed|Terminé
released|متاح مجددًا|Released|Libéré
cancelled|ملغى|Cancelled|Annulé
expired|منتهي المهلة|Expired|Expiré
ambiguous|ملتبس|Ambiguous|Ambigu
draft|مسودة|Draft|Brouillon
queued|بانتظار المزامنة|Queued|En attente
paused|متوقفة مؤقتًا|Paused|En pause
archived|مؤرشفة|Archived|Archivé
sufficient|بيانات كافية|Sufficient data|Données suffisantes
insufficient|بيانات غير كافية|Insufficient data|Données insuffisantes
stale|بيانات قديمة|Stale data|Données anciennes
partial|بيانات جزئية|Partial data|Données partielles
retry|تعذّر جلب الصفحة. تحقّق من الرابط وأعد المحاولة.|Check the URL and retry the request.|Vérifiez le lien et réessayez.
classify|راجع جميع الصفحات وصنّفها قبل المتابعة.|Review and classify all pages before continuing.|Classez toutes les pages avant de continuer.
validate|أكّد القواعد وشغّل التحليل التاريخي أولًا.|Confirm rules and run historical analysis first.|Confirmez les règles puis lancez l’analyse.
save|حفظ|Save|Enregistrer
preview|معاينة|Preview|Aperçu
parser|إعداد الاستخراج|Configure parser|Extraction
mode|صيغة المصدر|Source format|Format
template|اسم القالب|Template name|Nom du modèle
table|رقم الجدول|Table number|Numéro du tableau
section|القسم|Section|Section
article|المقالة|Article|Article
user|المشارك|Participant|Participant
status|الحالة|Status|État
date|التاريخ|Date|Date
accepted|قيمة التسجيل المقبول|Accepted registration marker|Valeur acceptée
min_bytes|حجم الإنجاز بالبايت|Completion threshold in bytes|Seuil en octets
open_slots|تجاهل الخانات الشاغرة وعلامات الاستفهام|Skip vacant and question-mark slots|Ignorer les places libres et les points d’interrogation
blank|حالة الخانة الفارغة|Blank status means|État vide
combined|الحد الإجمالي لكل الصفحات|Combined limit across all pages|Limite globale
before_assignment|تحقق شرط الحجم قبل الحجز|Threshold reached before assignment|Seuil atteint avant réservation
conflicting registration|حالتا تسجيل مختلفتان|Conflicting registration|Inscriptions contradictoires
ambiguous participant|هوية غير واضحة|Unclear participant|Identité incertaine
unknown status|علامة حالة غير معروفة|Unknown status marker|Statut inconnu
repeated|تسجيلات مكررة متطابقة|Repeated registrations|Inscriptions identiques
corroborated|هويات طابقت سجل الإنشاء|Identities corroborated by creation|Identités corroborées
unchecked|لم يُفحص سجل المقالة بعد|Article history not checked|Historique à vérifier
prior_rid|سجل سابق لبداية المسابقة|History predates contest|Historique antérieur
creator_mismatch|تحتاج هوية المنشئ إلى مراجعة|Creator needs review|Créateur à vérifier
stale_evidence|يلزم تحديث سجل المقالة|Refresh article evidence|Actualiser les preuves
awaiting_creation|بانتظار الإنشاء|Awaiting creation|En attente de création
title_history|عنوان مفقود له سجل يحتاج إلى مراجعة|Missing title with log activity|Titre absent avec journal
no_creation|لا دليل كافٍ على الإنشاء|Creation unverified|Création non vérifiée
other_growth|بلغ الحجم المطلوب بتعديل آخر|Threshold reached by another editor|Seuil atteint par un autre compte
below_threshold|دون الحجم المطلوب|Below size threshold|Taille insuffisante
redirect|تحويلة تحتاج إلى مراجعة|Redirect needs review|Redirection à vérifier
gap|سجل مقالة غير مكتمل|Incomplete article history|Historique incomplet
invalid|عنوان خارج نطاق المقالات أو غير صالح|Invalid or outside article namespace|Titre non admissible
expires_new|مدة حجز مقالة جديدة بالساعات (اختياري)|New article hours (optional)|Durée des créations en heures (facultatif)
expires_development|مدة حجز التطوير بالساعات (اختياري)|Development hours (optional)|Durée des améliorations en heures (facultatif)
expires|مدة الحجز بالساعات|Reservation duration in hours|Durée en heures
release|إنهاء احتساب الحجز عند انتهاء المهلة|Stop counting on expiry|Libérer à expiration
repeat|عتبة التكرار|Repeat threshold|Seuil de répétition
points_new|نقاط المقالة الجديدة المقبولة|Points per accepted new article|Points par nouvel article accepté
points_development|نقاط مهمة التطوير المقبولة|Points per accepted development|Points par amélioration acceptée
evidence|مرجع القرار|Decision evidence|Justificatif
confirm|أؤكد أن المنظمين وافقوا على هذه القواعد ومرجعها|I confirm organizer approval and supporting evidence|Je confirme l’accord des organisateurs et sa source
simulate|محاكاة دون حفظ|Simulate without saving|Simuler sans enregistrer
simulation|محاكاة من بداية المسابقة|Simulation from contest start|Simulation depuis le début
version|الإصدار|Version|Version
empty|لا توجد سجلات لهذا العرض.|No records for this view.|Aucun résultat.
synced|آخر مزامنة|Last sync|Dernière synchronisation
registered|المسجّلون|Registered|Inscrits
all|الكل|All|Tous
count|المجموع|Count|Total
peak|أعلى عدد متزامن|Peak concurrent|Maximum simultané
search|بحث|Search|Rechercher
filter|تصفية|Filter|Filtrer
revision|النسخة|Revision|Version source
diff|الفرق|Diff|Différence
review|مراجعة|Review|Vérifier
reason|سبب القرار|Decision rationale|Motif
information|طلب معلومات|More information|Informations
confirmed|مؤكّد|Confirmed|Confirmé
dismissed|مستبعد بعد المراجعة|Dismissed|Écarté
warning|تسجيل تنبيه أُرسل يدويًا|Record manual warning|Consigner un avertissement manuel
resolved|محلول|Resolved|Résolu
escalated|مُحال للجنة|Escalated|Transmis
appealed|قيد الطعن|Appealed|Contesté
rejected|مرفوض|Rejected|Refusé
export|تصدير|Export|Exporter
duplicate|نسخ الإعدادات|Duplicate setup|Dupliquer
history|تحليل السجل|Queue history|Analyser l’historique
activate|تفعيل المراقبة|Activate monitoring|Activer le suivi
pause|إيقاف مؤقت|Pause|Pause
archive|أرشفة|Archive|Archiver
reopen|إعادة الفتح|Reopen|Rouvrir
notice|النتائج أولية وتتطلب مراجعة بشرية. لا يمكن إثبات الالتزام عند نقص البيانات.|Results require human review. Incomplete data cannot establish compliance.|Une vérification humaine est nécessaire. Des données incomplètes ne prouvent pas la conformité.
discrepancy|تنص الصفحة على ٣ مقالات جديدة ومهمتين منفصلتين. الحد الإجمالي ٣ يحتاج إلى موافقة صريحة.|Published limits are three new and two development separately. A combined three needs explicit approval.|Les limites publiées sont trois créations et deux améliorations séparément. Un total de trois exige un accord explicite.
disabled|غير مفعّل|Disabled|Désactivé
access|تسجيل الدخول غير متاح حتى إعداد تفويض ويكيميديا. لوحات المنظّمين محمية.|Sign-in requires Wikimedia OAuth configuration. Organizer data remains protected.|Configurez OAuth Wikimedia pour vous connecter. Les données restent protégées.
subtitle|تتبّع الحجوزات عبر صفحات ويكيبيديا وراجع كل تغيير من نسخته الأصلية.|Track reservations across Wikipedia pages and check each change against its original revision.|Suivez les réservations et vérifiez chaque changement dans sa version d’origine.
title|كل حجوزات المسابقة في مكان واحد|One view of every reservation|Toutes les réservations en un seul endroit
independent|مشروع مجتمعي مستقل مفتوح المصدر، غير تابع لمؤسسة ويكيميديا.|An independent open-source community project, unaffiliated with the Wikimedia Foundation.|Projet communautaire libre et indépendant de la Fondation Wikimedia.
how|أدخل روابط المسابقة والقواعد. راجع شجرة الصفحات وحدّد صفحات الحجز. عاين الاستخراج ثم اختبر الحدود قبل الحفظ. شغّل التحليل التاريخي وراجع الفجوات قبل التفعيل.|Enter the contest and rules URLs. Classify the source tree. Preview extraction and simulate limits before saving. Queue history and check gaps before activation.|Indiquez les liens du concours et du règlement. Classez les pages, vérifiez l’extraction et simulez les limites. Analysez l’historique avant activation.
policy|نحفظ اسم حسابك العام ومعرّفه وسجل الحجوزات والقرارات للمراجعة. الوصول خاص بفريق المسابقة. اطلب التصحيح أو الحذف من المشرف. لا نعدّل ويكيبيديا.|We store public account names, identifiers, reservations and decisions for contest review. Access is restricted to the contest team. Contact the maintainer for corrections or deletion. No wiki edits.|Nous conservons les noms publics, identifiants, réservations et décisions pour l’équipe du concours. Demandez une correction ou un effacement au responsable. Aucune modification du wiki.
hint|أدخل اسم الوسيط أو رقم العمود بدءًا من ١. افصل علامات الحالة بفواصل إنجليزية.|Use parameter names or column numbers starting at 1. Separate markers with commas.|Indiquez les paramètres ou les numéros de colonne à partir de 1. Séparez les marqueurs par des virgules.
rulehint|اترك الحد فارغًا لتعطيله. يبدأ أول إصدار مع المسابقة وتسري التعديلات من وقت حفظها.|Blank limits are disabled. The first version starts with the contest. Changes apply from save time.|Laissez vide pour désactiver. La première version commence avec le concours, les suivantes dès leur enregistrement.
appeals|الطعون الخاصة|Private appeals|Recours privés
correction|طلب تصحيح مع رابط النسخة|Correction request with revision link|Demande de correction avec lien
suggest|استخراج مؤشرات من صفحة القواعد|Find rule candidates|Analyser le règlement
caution|ثقة منخفضة. راجع النطاق والوحدات قبل إدخال القيم يدويًا.|Low confidence. Check scope and units before entering any value.|Confiance faible. Vérifiez le périmètre et les unités.
role|الدور|Role|Rôle
source|المصدر|Source|Source
loading|جارٍ التحميل…|Loading…|Chargement…
add|إضافة|Add|Ajouter
print|طباعة|Print|Imprimer"""
CAT = {
    lang: {r[0]: r[i + 1] for r in (line.split("|") for line in STRINGS.splitlines())}
    for i, lang in enumerate(LANGS)
}


def words(request):
    return CAT[request.session.get("language", "ar")]


def context(request):
    return {
        "tabs": [
            "overview",
            "sources",
            "rules",
            "people",
            "reservation",
            "event",
            "episode",
            "issue",
            "quality",
            "notices",
            "scores",
            "settings",
        ],
        "formats": ["csv", "xlsx", "json", "wiki"],
        "t": words(request),
        "lang": request.session.get("language", "ar"),
    }
