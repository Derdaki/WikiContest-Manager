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
classify|راجع الصفحات غير المؤكدة وتحقق من وجود قوائم الحجز واكتمال الاكتشاف.|Check uncertain pages, reservation lists and discovery coverage.|Vérifiez les pages incertaines, les réservations et la couverture.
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
skip_example|استبعاد الصفوف المعلّمة صراحة بأنها أمثلة|Skip explicitly marked example rows|Ignorer les lignes marquées comme exemples
accepted|قيمة التسجيل المقبول|Accepted registration marker|Valeur acceptée
min_bytes|الحد الأدنى للمقالة الجديدة بالبايت|New article threshold in bytes|Seuil d’un nouvel article en octets
basis|طريقة احتساب الحجم|Size calculation|Calcul de la taille
basis_total|حجم المقالة|Article size|Taille de l’article
basis_nonbot|حجم المقالة باستثناء إضافات البوتات|Article size excluding bot additions|Taille hors ajouts automatisés
basis_participant|صافي تغيّر الحجم بتعديلات المنشئ|Creator’s net byte changes|Variation nette due au créateur
basis_help|يخص حد الحجم المقالات الجديدة فقط. للمسابقة الكبرى نعتمد ٤٠٠٠ بايت دون إضافات البوتات. يُعالج التطوير بعلامات الإنجاز الخاصة به.|The threshold is for new articles only. The Great Contest uses 4,000 bytes excluding bot additions. Development uses its own completion markers.|Seuls les nouveaux articles ont un seuil. Le Grand concours exige 4 000 octets hors ajouts automatisés. Les améliorations ont leurs propres marqueurs.
bot_unverified|تعذّر تحديد حجم إضافات البوتات|Bot-adjusted size needs review|Taille hors robots à vérifier
bot_growth|دون الحد بعد استبعاد إضافات البوتات|Below threshold excluding bot additions|Sous le seuil hors ajouts automatisés
net_below|صافي التعديلات دون الحد|Net byte changes below threshold|Variation nette sous le seuil
slot_version|إصدار الحساب|Counting version|Version du calcul
unfinished|حجوزات غير مكتملة|Active unfinished reservations|Réservations en cours
uncertain_slots|حجوزات غير مؤكدة|Uncertain reservations|Réservations incertaines
available_slots|أماكن متاحة|Available slots|Places disponibles
historical_cases|فترات التجاوز المحتملة في السجل|Historical potential violations|Dépassements historiques possibles
range_hint|يعكس النطاق الحجوزات غير المؤكدة. الأعداد تخص لقطة التحليل فقط. راجع الأدلة قبل الحجز.|Ranges reflect uncertain reservations. Counts apply at the analysis cutoff. Review the evidence before reserving.|Les intervalles reflètent les incertitudes à la date d’analyse. Vérifiez les preuves avant de réserver.
uncertain_end|انتهت الأدلة الكافية في هذا الوقت. لا يعني ذلك انتهاء التجاوز.|Evidence became uncertain here. The end of the excess is unverified.|Les preuves deviennent incertaines. La fin du dépassement reste à vérifier.
eligible_bytes|الحجم المحتسب|Eligible size|Taille admissible
net_bytes|صافي تعديلات المنشئ|Creator net change|Variation nette du créateur
bytes_hint|يعرض صافي التغيّر في الحجم بتعديلات المنشئ. لا يثبت مقدار النص المتبقي ولا يمنح نقاطًا.|Net change sums the creator’s signed byte differences. It cannot establish retained authorship or award points.|La variation nette cumule les écarts des modifications du créateur. Elle ne prouve pas le texte conservé et n’attribue aucun point.
old_snapshot|تعرض السجلات الأصلية لقطة سابقة. راجع الحساب المحدّث في ملف المشارك.|Original records use a previous snapshot. See the updated calculation in the participant profile.|Les données d’origine sont historiques. Consultez le calcul actualisé dans le profil.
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
how|سجّل الدخول بحساب ويكيميديا، ثم اختر تحليل المسابقة. أدخل رابطها وحدود الحجز. تابع التقدم من نظرة عامة، وراجع ملفات المشاركين والأدلة، ثم اختر التقارير للتنزيل.|Sign in with Wikimedia and choose Analyze contest. Enter the contest URL and limits. Follow progress in Overview, review participant profiles and evidence, then open Reports to download results.|Connectez-vous avec Wikimédia et choisissez Analyser le concours. Indiquez le lien et les limites. Suivez le traitement, examinez les profils et les preuves puis téléchargez les rapports.
confirm_marker|حدد علامة القبول من صفحة التسجيل واحفظها مع تصنيف الصفحة قبل المتابعة.|Check the registration page and save its accepted status alongside the page classification.|Vérifiez puis enregistrez le statut accepté de la page d’inscription avec son classement.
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
analyze|تحليل المسابقة|Analyze contest|Analyser le concours
start_here|ابدأ برابط المسابقة|Start with the contest URL|Commencer avec le lien du concours
quick_hint|سنكتشف القوائم ونقرأ سجل التعديلات ونفحص المقالات في الخلفية. تبقى النتائج خاصة ولا تُفعّل أي قاعدة.|We’ll find the lists, read their history and check articles in the background. This private analysis activates no rules.|Nous trouverons les listes et vérifierons les articles en arrière-plan. Aucune règle ne sera activée.
quick_dates|نستخدم تواريخ المسابقة الكبرى المعروفة. للمسابقات الأخرى نبدأ بآخر ٣٠ يومًا ونقترح موعد نهاية بعد ٣٠ يومًا. راجع المدة قبل الاعتماد.|Known Great Contest dates are used. Other contests start with the past 30 days and a proposed end 30 days from now. Check dates before approval.|Les dates connues du Grand concours sont utilisées. Sinon, la période proposée couvre 30 jours avant et après aujourd’hui.
limit_help|أدخل حدًا مشتركًا أو حدًا لكل نوع. يمكنك تركها فارغة ومراجعة اقتراحات صفحة القواعد لاحقًا.|Set a combined limit or separate limits. Leave blank to review suggested rules later.|Choisissez une limite globale ou par type. Laissez vide pour consulter les propositions plus tard.
private|تحليل خاص|Private analysis|Analyse privée
advanced|خيارات متقدمة|Advanced settings|Options avancées
optional|التواريخ والخيارات الإضافية|Dates and optional settings|Dates et paramètres facultatifs
saved|قوالبي المحفوظة|My saved templates|Mes modèles
template_save|حفظ الإعدادات كقالب|Save as template|Enregistrer le modèle
template_saved|حُفظ القالب. ستجده عند إنشاء مسابقة.|Template saved. Find it in new contest setup.|Modèle enregistré dans la création de concours.
import_setup|استيراد إعدادات مسابقة|Import configuration|Importer la configuration
bad_setup|تعذّر قراءة البيانات. تحقّق من رابط صفحة المسابقة والتواريخ أو ملف الإعدادات.|Check the contest page URL, dates or configuration file.|Vérifiez le lien du concours, les dates ou le fichier.
analysis|تحليل الصفحات|Analysis|Analyse
idle|بانتظار البدء|Ready to start|Prêt
running|جارٍ التحليل|Running|En cours
backoff|بانتظار استئناف الاتصال بويكيميديا|Waiting for Wikimedia|En attente de Wikimedia
done|انتهت المعالجة|Processing finished|Traitement terminé
failed|تعذّر إكمال التحليل|Analysis interrupted|Analyse interrompue
processed_now|الصفحات المفحوصة|Pages processed|Pages traitées
detect|تعرّفنا على|Detected|Détecté
articles|فحص المقالات|Article checks|Vérification des articles
publish|إعداد النتائج الخاصة|Preparing private results|Préparation des résultats privés
checking|جمع سجل التعديلات|Collecting history|Collecte de l’historique
detecting|تحديد القوائم|Identifying lists|Identification des listes
resume|استئناف|Resume|Reprendre
cancel|إلغاء التحليل|Cancel analysis|Annuler l’analyse
retry_work|إعادة المحاولة|Retry|Réessayer
refresh|تحديث التحليل|Refresh analysis|Actualiser l’analyse
next_run|الموعد التالي المتاح|Next eligible update|Prochaine mise à jour possible
waiting|بانتظار الفحص الآلي|Waiting for automatic checks|Vérifications en attente
awaiting_checks|بانتظار الفحص الآلي|Awaiting checks|À vérifier automatiquement
human_review|تحتاج إلى قرار بشري|Need human review|Examen humain requis
failed_checks|تعذر فحصها|Checks failed|Échecs
checked|اكتملت قراءتها|Checked|Vérifiés
total_articles|المقالات المطلوبة|Eligible articles|Articles concernés
no_data|لم نجمع سجل الحجز بعد. ابدأ التحليل لرؤية المشاركين والحجوزات.|History has not been collected. Start analysis to see people and reservations.|Lancez l’analyse pour afficher les participants et réservations.
queue_help|تبدأ الدفعات تلقائيًا كل خمس دقائق. يمكنك مغادرة الصفحة والعودة لاحقًا.|The worker checks the queue every five minutes. You can leave this page.|La file est vérifiée toutes les cinq minutes. Vous pouvez quitter cette page.
no_sources|لم نجد قائمة حجوزات مؤكدة. راجع الصفحات المقترحة أو أضف رابط القائمة ثم استأنف التحليل.|No confirmed reservation lists. Review suggested pages or add a list, then resume.|Vérifiez les pages proposées ou ajoutez une liste avant de reprendre.
work_error|توقف التحليل. تحقق من المصادر وأعد المحاولة من آخر نقطة محفوظة.|Check the sources and retry from the last checkpoint.|Vérifiez les sources puis reprenez le traitement.
api_wait|تأخر رد ويكيميديا. ستُعاد المحاولة تلقائيًا ما لم يتوقف التحليل.|Wikimedia is busy. Automatic retries continue until the analysis stops.|Wikimedia est occupé. Les tentatives reprendront automatiquement.
fetch_failed|تعذر جلب بعض السجلات. أعد محاولة فحص المقالات المتبقية.|Some histories were unavailable. Retry the outstanding checks.|Relancez les vérifications en échec.
reports|التقارير|Reports|Rapports
report_hint|للحصول على تقرير مخصص افتح القسم المطلوب، حدّد المرشحات، ثم اختر صيغة التنزيل أو الطباعة.|Open a section to filter, export or print a custom report.|Ouvrez une section pour filtrer, exporter ou imprimer.
global|الحد المشترك|Combined limit|Limite globale
configured|حدودك المقترحة|Your proposed limits|Limites proposées
separate|حدود منفصلة|Separate limits|Limites distinctes
compare|مقارنة الحدود|Compare limits|Comparer les limites
before|قبل التجاوز|Before crossing|Avant dépassement
excess|فوق الحد|Excess|Excédent
duration|المدة المرصودة|Observed duration|Durée observée
open|مستمرة عند آخر تحديث|Open at cutoff|En cours à la dernière collecte
confidence|تغطية الأدلة|Evidence coverage|Couverture des preuves
events_hint|اختر تعديلًا لمراجعة الدليل. الفترة المستمرة تُحسب مرة واحدة حتى ينخفض العدد إلى الحد المسموح.|Select a revision to inspect evidence. A continuous excess counts once until the count returns to the limit.|Sélectionnez une révision. Un dépassement continu compte une seule fois.
no_cases|لم تظهر فترات في البيانات المتاحة. قد تُغيّر الأدلة الناقصة النتيجة.|No periods observed. Missing evidence could change this result.|Aucune période observée. Des données manquantes peuvent modifier ce résultat.
profile|ملف المشارك|Participant profile|Profil
uncertain|تحتاج مراجعة التصنيف|Check classification|Classement à vérifier
bulk|تطبيق على المحدد|Apply to selected|Appliquer à la sélection
choose_rows|اختر صفحة أو أكثر أولًا.|Select at least one page.|Sélectionnez au moins une page.
select_visible|تحديد الصفحات الظاهرة|Select visible pages|Tout sélectionner à l’écran
show_hidden|إظهار الصفحات المستبعدة|Show excluded pages|Afficher les pages exclues
detected_help|نستخدم القوائم المعروفة تلقائيًا. راجع الصفحات غير المؤكدة فقط. استبعد أي صفحة لا تسجّل حجوزات.|Recognized lists are used automatically. Review only uncertain pages and exclude irrelevant ones.|Les listes reconnues sont automatiques. Vérifiez les pages incertaines et excluez les autres.
preset|إعداد معتمد على بنية المسابقة|Known contest format|Format connu
auto_template|صفوف متكررة لمشاركين|Repeated entry template|Modèle répété
auto_table|جدول مشاركين أو حجوزات|Participant or booking table|Tableau de réservations
auto_list|قائمة موقّعة|Signed list|Liste signée
stylesheet|ملف تنسيق أو برمجة|Stylesheet or script|Feuille de style ou script
template_page|صفحة قالب|Template page|Modèle
documentation|صفحة شرح|Documentation|Documentation
individual|تقرير فردي|Individual report|Rapport individuel
unrelated|خارج نطاق المسابقة|Outside contest|Hors concours
demo|جولة تجريبية|Guided demo|Visite guidée
demo_hint|كل الأسماء والعناوين في هذه الجولة وهمية. غيّر القاعدة ثم افتح إحدى الفترات لترى كيف تغيّر العدد.|All entries are fictional. Switch rules and open a period to see how the count changed.|Toutes les données sont fictives. Changez de règle et ouvrez une période.
step_sources|راجع المصادر المقترحة|Review suggested sources|Vérifier les sources
step_history|تابع التحليل|Follow progress|Suivre l’analyse
step_compare|افحص الفترات والأدلة|Inspect periods and evidence|Examiner les preuves
details|تفاصيل الفترة|Period details|Détails de la période
filters|تصفية|Filter|Filtrer
hold|مسودة محمية. يسمح بالتحليل الخاص والمحاكاة فقط.|Protected draft. Private analysis and simulations only.|Brouillon protégé. Analyse privée et simulations uniquement.
workflow|مسار المسابقة|Contest workflow|Parcours du concours
official|اعتماد القاعدة رسميًا|Approve official rule|Approuver la règle
technical|التفاصيل التقنية|Technical details|Détails techniques
all_dates|فترة التحليل|Analysis period|Période d’analyse
no_policy|لم تُعتمد قاعدة. يمكنك فحص سيناريو خاص دون إرسال تنبيهات.|No approved policy. Explore a private scenario without sending warnings.|Aucune règle approuvée. Essayez une simulation privée.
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
            "people",
            "reservation",
            "episode",
            "reports",
            "settings",
        ],
        "formats": ["csv", "xlsx", "json", "wiki"],
        "t": words(request),
        "lang": request.session.get("language", "ar"),
    }
