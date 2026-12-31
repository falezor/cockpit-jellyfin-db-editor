"use strict";

const language = window.cockpit?.language || navigator.language;
let polish = language.toLowerCase().startsWith("pl");
const strings = {
    updates: ["Updates", "Aktualizacje"],
    dailyUpdates: ["Check GitHub every 24 hours", "Sprawdzaj GitHub co 24 godziny"],
    checkUpdate: ["Check now", "Sprawdź teraz"],
    installUpdate: ["Update plugin", "Zaktualizuj wtyczkę"],
    reloadUpdate: ["Reload plugin", "Wczytaj wtyczkę ponownie"],
    releaseNotes: ["Release notes", "Opis wydania"],
    checkingUpdate: ["Checking GitHub…", "Sprawdzanie GitHuba…"],
    updateAvailable: ["Update available", "Dostępna aktualizacja"],
    currentUpdate: ["No newer release", "Brak nowszego wydania"],
    updateError: ["Cannot verify the release. Check the connection and retry.", "Nie udało się zweryfikować wydania. Sprawdź połączenie i spróbuj ponownie."],
    updateWait: ["Close the working copy and finish active operations first.", "Najpierw zamknij kopię roboczą i zakończ trwające operacje."],
    updatePrompt: ["Install the verified package for all Cockpit users? Jellyfin will keep running.", "Zainstalować zweryfikowany pakiet dla wszystkich użytkowników Cockpita? Jellyfin będzie działać dalej."],
    installingUpdate: ["Verifying and installing…", "Trwa weryfikacja i instalacja…"],
    updateFailed: ["Update not confirmed. Check the installed version and package manager.", "Nie potwierdzono aktualizacji. Sprawdź zainstalowaną wersję i menedżer pakietów."],
    updateDone: ["Installed. Reload the plugin.", "Zainstalowano. Wczytaj wtyczkę ponownie."],
    importBackup: ["Import backup", "Importuj backup"],
    imported: ["Imported", "Zaimportowany"],
    downloadBackup: ["Download .db", "Pobierz .db"],
    downloadPortable: ["Export .jfbackup", "Eksportuj .jfbackup"],
    invalidPortable: ["Invalid .jfbackup file or checksum.", "Nieprawidłowy plik .jfbackup lub suma kontrolna."],
    downloadReady: ["File sent to browser", "Plik przekazany przeglądarce"],
    transferFailed: ["Transfer failed.", "Transfer nie powiódł się."],
    staleArchive: ["The database or backup list changed. Reopen Backups and confirm again.", "Zmieniono bazę lub listę backupów. Otwórz Backupy ponownie i potwierdź operację."],
    invalidBackup: ["Choose a complete, standalone Jellyfin SQLite backup.", "Wybierz kompletną, samodzielną bazę SQLite Jellyfina."],
    wrongSchema: ["The backup and server have different database schemas. Choose a compatible backup.",
        "Schemat backupu różni się od schematu bazy serwera. Wybierz zgodną kopię."],
    changedDuringWrite: ["The database changed during this operation. Check the current server data before retrying.",
        "Baza zmieniła się podczas operacji. Sprawdź aktualne dane serwera przed ponowną próbą."],
    storageConflict: ["Storage changed or is unavailable. Check the library mounts and reopen the working copy.",
        "Dysk jest niedostępny lub zmienił się punkt montowania. Sprawdź dyski bibliotek i otwórz nową kopię roboczą."],
    recordConflict: ["The record or its dependencies changed on the server", "Rekord lub jego powiązania zmieniły się na serwerze"],
    repairConflict: ["Repair data changed. Scan a new working copy.", "Dane uległy zmianie. Przeskanuj nową kopię roboczą."],
    cleanupConflict: ["Orphan references changed. Scan a new working copy before cleanup.",
        "Zmieniły się osierocone powiązania. Przeskanuj nową kopię roboczą przed czyszczeniem."],
    validating: ["Verifying database…", "Weryfikacja bazy…"],
    importNote: ["Import a trusted .jfbackup or standalone SQLite backup. The active database will stay unchanged.",
        "Importuj zaufany plik .jfbackup lub samodzielną kopię SQLite. Aktywna baza pozostanie bez zmian."],
    downloadNote: ["This file contains private server data, including accounts and watch history. Store it securely.",
        "Plik zawiera prywatne dane serwera, w tym konta i historię oglądania. Przechowuj go w bezpiecznym miejscu."],
    retain: ["Automatic backups to keep", "Liczba automatycznych kopii"],
    unlimited: ["Unlimited", "Bez limitu"],
    retention: ["Save limit", "Zapisz limit"],
    retentionSaved: ["Server limit saved", "Zapisano limit serwera"],
    automatic: ["Automatic", "Automatyczne"],
    retentionNote: ["Shared by all administrators. Applies when saving the limit and after successful uploads with backup. Manual, imported and unclassified backups are excluded.",
        "Limit wspólny dla administratorów. Działa przy zapisie limitu i po udanym uploadzie z backupem. Pomija kopie ręczne, importowane i bez oznaczenia."],
    pruning: ["Oldest automatic backups to permanently delete", "Najstarsze automatyczne kopie do trwałego usunięcia"],
    pruneFailed: ["Could not remove", "Nie udało się usunąć"],
    settings: ["Account settings", "Ustawienia konta"],
    saveSettings: ["Save settings", "Zapisz ustawienia"],
    defaults: ["Restore defaults", "Przywróć domyślne"],
    language: ["Language", "Język"],
    theme: ["Theme", "Motyw"],
    auto: ["Automatic", "Automatycznie"],
    dark: ["Dark", "Ciemny"],
    light: ["Light", "Jasny"],
    off: ["Off", "Wyłączone"],
    limit: ["Records per page", "Rekordy na stronę"],
    minutes: ["Close inactive copy after", "Zamknij nieaktywną kopię po"],
    warn: ["Warn before expiry", "Ostrzegaj przed wygaśnięciem"],
    interval: ["Refresh service status every", "Odświeżaj stan usługi co"],
    width: ["Side panel width (px)", "Szerokość panelu (px)"],
    thumbnails: ["Show artwork", "Pokazuj miniatury"],
    customPath: ["Database path (blank for automatic)", "Ścieżka bazy (pusta = automatyczna)"],
    customInfo: ["Applies to the next copy. A custom path disables upload. Service controls and backups always use the server configuration.",
        "Dotyczy następnej kopii. Własna ścieżka wyłącza upload. Obsługa usługi i backupy zawsze korzystają z konfiguracji serwera."],
    hidePanel: ["Hide panel", "Ukryj panel"],
    collapsed: ["Collapse side panel", "Zwiń panel boczny"],
    showPanel: ["Show panel", "Pokaż panel"],
    remaining: ["Copy expires in", "Kopia wygaśnie za"],
    extend: ["Extend session", "Przedłuż sesję"],
    customCopy: ["Custom copy · Upload disabled", "Własna kopia · Upload wyłączony"],
    history: ["Operation history", "Historia operacji"],
    historyInfo: ["Newest first · 50 per page · 100 MiB · Reported Cockpit account", "Od najnowszych · 50 na stronę · 100 MiB · Konto zgłoszone przez Cockpit"],
    compareDB: ["Compare databases", "Porównaj bazy"],
    base: ["Reference backup", "Backup odniesienia"],
    target: ["Compare with", "Porównaj z"],
    current: ["Current server database", "Aktualna baza serwera"],
    added: ["Added", "Dodane"],
    removed: ["Removed", "Usunięte"],
    modified: ["Modified", "Zmienione"],
    comparisonScope: ["Media IDs, paths, types and editable metadata · First 500 differences, values up to 300 characters",
        "Identyfikatory mediów, ścieżki, typy i edytowalne metadane · Pierwsze 500 różnic, wartości do 300 znaków"],
    keepBackup: ["Keep a backup before upload", "Zachowaj backup przed uploadem"],
    noBackup: ["No backup will be kept after a successful upload.", "Po udanym uploadzie nie pozostanie backup sprzed tej operacji."],
    sqlTitle: ["SQL · working copy", "SQL · kopia robocza"],
    sqlHelp: ["One read-only query on the working copy. Up to 200 rows, 64 columns and 1,000 characters per cell.",
        "Jedno zapytanie tylko do odczytu na kopii roboczej. Do 200 wierszy, 64 kolumn i 1000 znaków na komórkę."],
    runSQL: ["Run query", "Wykonaj zapytanie"],
    script: ["Preview changes as SQL", "Pokaż zmiany jako SQL"],
    download: ["Download .sql", "Pobierz .sql"],
    scriptInfo: ["Preview only. This script omits upload conflict checks and backups.", "Podgląd zmian. Skrypt nie zawiera kontroli konfliktów ani backupu wykonywanego przez upload."],
    rowsShown: ["Rows displayed", "Wyświetlone wiersze"],
    truncated: ["Partial result", "Wynik częściowy"],
    lastJob: ["Last server operation", "Ostatnia operacja serwera"],
    preflight: ["Checking the database and free space", "Sprawdzanie bazy i wolnego miejsca"],
    stoppingService: ["Stopping Jellyfin", "Zatrzymywanie Jellyfina"],
    savingBackup: ["Creating safety backup", "Tworzenie kopii bezpieczeństwa"],
    checkingCopy: ["Checking the backup and preparing data", "Kontrola backupu i przygotowanie danych"],
    replacing: ["Replacing and verifying the database", "Podmiana i weryfikacja bazy"],
    checkingStartup: ["Checking Jellyfin startup", "Sprawdzanie uruchomienia Jellyfina"],
    recovering: ["Restoring previous state", "Przywracanie poprzedniego stanu"],
    recoveryFailed: ["Recovery incomplete. Check the service and backup before continuing.",
                     "Odzyskiwanie niepełne. Sprawdź usługę i backup przed kontynuacją."],
    operationError: ["Operation failed", "Operacja nie powiodła się"],
    unconfirmed: ["Result unknown. Check the database and service before retrying.",
                  "Wynik niepotwierdzony. Sprawdź bazę i usługę przed ponowieniem."],
    conflict: ["Conflict · database unchanged", "Konflikt · baza nie została podmieniona"],
    rollbackDone: ["Previous database reinstated", "Przywrócono poprzednią bazę"],
    completed: ["Completed", "Zakończono"],
    locked: ["Another server operation holds the lock. Try again when it finishes.",
             "Inna operacja blokuje dostęp do bazy. Spróbuj ponownie po jej zakończeniu."],
    disconnectedJob: ["No confirmation from the server. The operation may still be running. Refresh and check its result before retrying.",
                      "Brak potwierdzenia z serwera. Operacja może nadal trwać. Odśwież i sprawdź wynik przed ponowieniem."],
    noSpace: ["Not enough free space for a safe backup and replacement.", "Za mało miejsca na bezpieczny backup i podmianę."],
    upload: ["Upload", "Upload"],
    uploadSafety: ["Pre-upload safety backup", "Kopia bezpieczeństwa sprzed uploadu"],
    uploadInfo: ["Apply changes to the server database? Active streams will stop. Conflicts cancel the upload. After success the working copy closes and the previous service state is restored.",
        "Zastosować zmiany w bazie serwera? Operacja przerwie aktywne transmisje. Konflikt przerwie upload. Po udanym zapisie kopia robocza zostanie zamknięta, a usługa wróci do poprzedniego stanu."],
    uploading: ["Saving changes to Jellyfin…", "Zapisywanie zmian w Jellyfinie…"],
    uploaded: ["Records saved on the server", "Rekordy zapisane na serwerze"],
    editedCount: ["Edited", "Edycje"],
    deletedCount: ["Deleted", "Usunięcia"],
    uploadConflict: ["Conflict. The server database was not replaced. Review your edits and open a fresh copy.",
        "Konflikt. Baza serwera nie została podmieniona. Sprawdź swoje zmiany i otwórz świeżą kopię."],
    uploadFailed: ["Upload failed. Check the service and safety backup.", "Upload nie powiódł się. Sprawdź usługę i backup bezpieczeństwa."],
    uploadRolledBack: ["Upload failed. The previous database was reinstated.", "Upload nie powiódł się. Przywrócono poprzednią bazę."],
    deleteBackup: ["Delete backup", "Usuń backup"],
    deleteInfo: ["This permanently deletes only the selected backup file. The server database will stay unchanged.",
        "Ten plik backupu zostanie trwale usunięty. Baza serwera pozostanie bez zmian."],
    lastBackup: ["This is the last backup on the list.", "To ostatni backup na liście."],
    deletedBackup: ["Backup deleted", "Usunięto backup"],
    manual: ["Manual", "Ręczny"],
    safety: ["Pre-restore safety backup", "Kopia bezpieczeństwa sprzed przywrócenia"],
    legacy: ["Older backup · type unknown", "Starszy backup · typ nieznany"],
    list: ["Backups", "Backupy"],
    archiveHint: ["Server time shown in your local time zone · Size · Reported Cockpit account", "Czas lokalny · Rozmiar · Konto zgłoszone przez Cockpit"],
    restore: ["Restore", "Przywróć"],
    noBackups: ["No backups found.", "Brak backupów."],
    restoreInfo: ["This replaces the entire database, including accounts and watch history. Active streams will stop. No new backup will be saved. If you need the current state later, create a manual backup first.",
        "Zastąpisz całą bazę, w tym konta i historię oglądania. Aktywne transmisje zostaną przerwane. Nie powstanie nowy backup. Jeśli chcesz zachować obecny stan, najpierw wykonaj ręczny backup."],
    restored: ["Database restored", "Przywrócono bazę"],
    rolledBack: ["Restore failed. Previous database reinstated.", "Przywracanie nie powiodło się. Przywrócono poprzednią bazę."],
    aborted: ["Restore aborted before replacement.", "Przerwano przed podmianą bazy."],
    stale: ["The server database was replaced. Upload is blocked. Review your changes before closing this copy and creating a new one.",
        "Baza serwera została podmieniona. Upload zablokowany. Sprawdź swoje zmiany przed zamknięciem kopii i utworzeniem nowej."],
    sourceUnavailable: ["Cannot access the server database. Check the path and permissions before retrying.",
        "Brak dostępu do bazy serwera. Sprawdź ścieżkę i uprawnienia przed ponowną próbą."],
    start: ["Start Jellyfin", "Uruchom Jellyfina"],
    stop: ["Stop Jellyfin", "Zatrzymaj Jellyfina"],
    backup: ["Back up original database", "Utwórz backup oryginalnej bazy"],
    startInfo: ["Start jellyfin.service on this server?", "Uruchomić usługę jellyfin.service na tym serwerze?"],
    stopInfo: ["This will interrupt all active Jellyfin streams. The server will stay stopped until started again.",
        "Zatrzymanie przerwie wszystkie aktywne transmisje. Serwer pozostanie zatrzymany do ponownego uruchomienia."],
    backupInfo: ["Back up the server database to /var/backups/cockpit-jellyfin-db-editor/ without changing the service state. Working copy edits are excluded.",
        "Zapisać bazę serwera w /var/backups/cockpit-jellyfin-db-editor/ bez zmiany stanu usługi? Backup nie zawiera zmian z kopii roboczej."],
    limited: ["Enable Administrative access in Cockpit to manage the service or create a backup.",
        "Aby sterować usługą lub utworzyć backup, włącz dostęp administracyjny w Cockpicie."],
    adminInfo: ["Cockpit administrative access enabled. The working copy still uses your login account.",
        "Dostęp administracyjny Cockpita aktywny. Kopia robocza nadal działa na koncie logowania."],
    serviceFailed: ["Could not confirm completion. Check service status and backups.",
        "Nie udało się potwierdzić wykonania. Sprawdź stan usługi i backupy."],
    verified: ["Backup verified", "Backup zweryfikowany"],
    walAccess: ["Enable Administrative access in Cockpit and retry to copy the active Jellyfin database.",
                "Włącz dostęp administracyjny w Cockpicie i ponów tworzenie kopii działającej bazy Jellyfina."],
    copyFailed: ["Could not copy the live database. Check service status and free space, then retry.",
                 "Nie udało się skopiować aktywnej bazy. Sprawdź stan usługi i wolne miejsce, następnie ponów próbę."],
    unstable: ["Cannot confirm a clean stop. Check Jellyfin and the WAL/SHM files, then retry.",
               "Nie można potwierdzić bezpiecznego zatrzymania. Sprawdź stan Jellyfina oraz pliki WAL/SHM i ponów próbę."],
    collection: ["Library", "Biblioteka"],
    collections: ["All libraries", "Wszystkie biblioteki"],
    everything: ["All titles", "Wszystkie tytuły"],
    problems: ["All problems · scan disks", "Wszystkie problemy · skanuj dyski"],
    issues: ["All problems", "Wszystkie problemy"],
    scan: ["Scan again", "Skanuj ponownie"],
    scanning: ["Checking paths…", "Sprawdzanie ścieżek…"],
    record: ["Record details", "Szczegóły rekordu"],
    offline: ["Mount unavailable", "Brak montowania"],
    detached: ["Device disconnected", "Urządzenie odłączone"],
    unmounted: ["Device present but not mounted", "Urządzenie obecne, ale niezamontowane"],
    diskCheck: ["Check library folders", "Sprawdź foldery bibliotek"],
    diskNote: ["Folder · Current mount / Status · Records", "Folder · Bieżące montowanie / Stan · Rekordy"],
    issueFilter: ["Problem type", "Rodzaj problemu"],
    emptyRoot: ["Library folder empty", "Pusty folder biblioteki"],
    unsafeDisk: ["Deletion blocked. Check storage and rescan.", "Usuwanie zablokowane. Sprawdź dyski i ponów skan."],
    skipped: ["Skipped for safety", "Pominięto ze względów bezpieczeństwa"],
    storageChanged: ["File or mount status changed. Undo the deletion and rescan.",
        "Zmienił się stan pliku lub montowania. Cofnij usunięcie, jeśli jest w kopii, i ponów skan."],
    tooMany: ["Select at most 50,000 records including children.", "Wybierz maksymalnie 50 000 rekordów wraz z zależnymi."],
    orphans: ["Orphan references", "Osierocone powiązania"],
    clean: ["Clean working copy", "Wyczyść w kopii roboczej"],
    orphanNote: ["Rows referencing missing BaseItems. UserData and BaseItems are excluded.",
        "Wiersze wskazujące na brakujące rekordy BaseItems. Pominięto tabele UserData i BaseItems."],
    separateCleanup: ["Upload or undo pending changes first. Cleanup is a separate operation.",
        "Najpierw wyślij lub cofnij zmiany. Czyszczenie jest osobną operacją."],
    orphanConflict: ["References changed. Scan again.", "Powiązania uległy zmianie. Ponów skan."],
    rootDown: ["Library folder unavailable", "Folder biblioteki niedostępny"],
    virtual: ["No local path", "Brak lokalnej ścieżki"],
    dupPath: ["Duplicate path", "Duplikat ścieżki"],
    dupTitle: ["Possible duplicate title", "Możliwy duplikat tytułu"],
    dupEpisode: ["Duplicate episode", "Duplikat odcinka"],
    diagnostics: ["Server diagnostics", "Diagnostyka serwera"],
    close: ["Close", "Zamknij"],
    readonly: ["Working copy · Upload and restore modify the server database", "Kopia robocza · Upload i przywracanie zmieniają bazę serwera"],
    undo: ["Undo", "Cofnij"],
    compare: ["Compare", "Porównaj"],
    diffTitle: ["Changes since the copy was created", "Zmiany od utworzenia kopii"],
    dirty: ["Changed records", "Zmienione rekordy"],
    pick: ["Select problems · all pages", "Zaznacz problemy · wszystkie strony"],
    clear: ["Clear selection", "Odznacz"],
    remove: ["Delete selected", "Usuń zaznaczone"],
    removeOne: ["Delete from copy", "Usuń z kopii"],
    removeGroup: ["Delete entire series", "Usuń cały serial"],
    save: ["Apply to copy", "Zapisz w kopii"],
    cancel: ["Cancel", "Anuluj"],
    deleted: ["Deleted", "Usunięto"],
    extra: ["Additional child records included", "W tym dodatkowe rekordy podrzędne"],
    filesSafe: ["Media files and the original database will stay unchanged.", "Pliki multimedialne i oryginalna baza pozostaną bez zmian."],
    discard: ["Discard changes?", "Porzucić zmiany?"],
    discardInfo: ["Closing this copy will permanently discard its changes.", "Zamknięcie kopii bezpowrotnie usunie wprowadzone zmiany."],
    draftInfo: ["Close without applying the edited fields?", "Zamknąć bez zapisania pól w kopii?"],
    noProblems: ["No problems in the current selection.", "Brak problemów w bieżących wynikach."],
    invalidField: ["Check the title, lengths and numeric fields.", "Sprawdź tytuł, długość tekstu i pola liczbowe."],
    protected: ["Invalid selection or protected dependent record.", "Nieprawidłowe zaznaczenie lub chroniony rekord zależny."],
    failedEdit: ["Operation failed.", "Operacja nie powiodła się."],
    pageCheck: ["Select this page", "Zaznacz tę stronę"],
    Name: ["Title", "Tytuł"],
    OriginalTitle: ["Original title", "Oryginalny tytuł"],
    SortName: ["Sort title", "Tytuł do sortowania"],
    ProductionYear: ["Year", "Rok"],
    ParentIndexNumber: ["Season number", "Numer sezonu"],
    IndexNumber: ["Index number", "Numer pozycji"],
    Overview: ["Overview", "Opis"],
    library: ["Media library", "Biblioteka multimediów"],
    open: ["Create working copy", "Utwórz kopię roboczą"],
    release: ["Close copy", "Zamknij kopię"],
    hint: ["Closing the copy or reaching the inactivity timeout discards unsaved edits.",
           "Zamknięcie kopii lub upływ czasu bezczynności usuwa niewysłane zmiany."],
    copying: ["Creating a private snapshot…", "Tworzenie prywatnej kopii…"],
    snapshot: ["Working copy created", "Utworzono kopię roboczą"],
    search: ["Title or path", "Tytuł lub ścieżka"],
    name: ["Title", "Tytuł"],
    media: ["Type", "Typ"],
    location: ["Path", "Ścieżka"],
    apply: ["Search", "Szukaj"],
    all: ["All types", "Wszystkie typy"],
    prev: ["Previous", "Wstecz"],
    next: ["Next", "Dalej"],
    empty: ["No matching media", "Brak pasujących multimediów"],
    expired: ["Copy closed due to inactivity.", "Kopia zamknięta z powodu bezczynności."],
    timeout: ["Snapshot timed out. Try again later.", "Przekroczono czas kopiowania. Spróbuj ponownie później."],
    sqlite: ["SQLite error. Check access to the database, WAL and SHM files and available temporary space.",
             "Błąd SQLite. Sprawdź dostęp do bazy i plików WAL oraz SHM, a także miejsce na pliki tymczasowe."],
    disconnected: ["Library session interrupted.", "Przerwano sesję biblioteki."],
    refresh: ["Refresh", "Odśwież"],
    checking: ["Checking the server…", "Sprawdzanie serwera…"],
    updated: ["Last checked", "Ostatnio sprawdzono"],
    error: ["Could not read diagnostics.", "Nie udało się odczytać diagnostyki."],
    account: ["Cockpit account", "Konto Cockpita"],
    permissions: ["Process privileges", "Uprawnienia procesu"],
    user: ["User", "Użytkownik"],
    server: ["Installed server package", "Zainstalowany pakiet serwera"],
    serviceUser: ["Service account", "Konto usługi"],
    database: ["Database", "Baza danych"],
    path: ["Checked path", "Sprawdzana ścieżka"],
    source: ["Path source", "Źródło ścieżki"],
    default: ["Ubuntu default", "Domyślna dla Ubuntu"],
    file: ["Database file", "Plik bazy"],
    found: ["Found", "Znaleziono"],
    missing: ["File not found", "Nie znaleziono pliku"],
    invalid: ["Not a regular file", "Ścieżka nie wskazuje na zwykły plik"],
    denied: ["Access denied", "Brak dostępu"],
    size: ["File size", "Rozmiar pliku"],
    read: ["Read file", "Odczyt pliku"],
    write: ["Write file", "Zapis do pliku"],
    directory: ["Write in parent folder", "Zapis w folderze bazy"],
    volumes: ["Mount points", "Punkty montowania"],
    filesystem: ["File system", "System plików"],
    unknown: ["Unavailable", "Brak danych"],
    yes: ["Yes", "Tak"],
    no: ["No", "Nie"],
    active: ["Running", "Uruchomiona"],
    inactive: ["Stopped", "Zatrzymana"],
    failed: ["Failed", "Awaria"],
    "not-found": ["Service not found", "Nie znaleziono usługi"],
    masked: ["Masked", "Zamaskowana"],
    activating: ["Starting", "Uruchamianie"],
    deactivating: ["Stopping", "Zatrzymywanie"],
};
const label = key => strings[key]?.[polish ? 1 : 0] || key;
const element = id => document.getElementById(id);
// The sticky toolbar can wrap when labels, zoom or the Cockpit frame change.
const toolbar = element("tools");
new ResizeObserver(() => {
    element("browser").style.setProperty("--tools-height", toolbar.offsetHeight + "px");
}).observe(toolbar, {box:"border-box"});
const defaults = {language:"auto", theme:"auto", limit:50, minutes:30, warn:5, refresh:5,
    thumbnails:true, backup:true, collapsed:false, width:280, custom:""};
let prefs = defaults, configured = false, diagnostics, pollTimer, clockTimer, deadline, customCopy = "";
const darkMode = matchMedia("(prefers-color-scheme: dark)");
function setTheme() {
    document.documentElement.dataset.theme = prefs.theme === "auto" ? (darkMode.matches ? "dark" : "light") : prefs.theme;
}
darkMode.addEventListener("change", setTheme);
setTheme();

const repairUI = createRepair(() => polish ? "pl" : "en",
    plan => loadPage(currentPage, {action:"repairApply", plan}));
element("repair").onclick = () => loadPage(currentPage, {action:"repairScan"});

function translate() {
    repairUI.translate();
    document.documentElement.lang = polish ? "pl" : "en";
    document.querySelectorAll("[data-label]").forEach(node => {
        if (node.id !== "notice" || node.getAttribute("role") !== "alert" && !channel)
            node.textContent = label(node.dataset.label);
    });
    element("pageCheck").title = label("pageCheck");
    element("pageCheck").setAttribute("aria-label", label("pageCheck"));
    renderUpdate();
}

function applyPreferences(values) {
    const languageChanged = !configured || prefs.language !== values.language;
    prefs = values;
    configured = true;
    polish = (prefs.language === "auto" ? language : prefs.language).toLowerCase().startsWith("pl");
    setTheme();
    if (languageChanged) translate();
    element("settings").disabled = false;
    element("browser").style.setProperty("--panel-width", prefs.width + "px");
    element("browser").classList.toggle("collapsed", prefs.collapsed);
    element("togglePanel").textContent = label(prefs.collapsed ? "showPanel" : "hidePanel");
    element("togglePanel").setAttribute("aria-expanded", String(!prefs.collapsed));
    clearInterval(pollTimer);
    if (prefs.refresh) pollTimer = setInterval(pollService, prefs.refresh * 1000);
}

function fillSettings(values) {
    const choices = element("choices");
    choices.replaceChildren();
    element("settingsError").textContent = "";
    const fields = {language:["auto","pl","en"], theme:["auto","light","dark"], limit:[25,50,100,200],
        minutes:[10,15,30,60,120], warn:[0,1,2,5], refresh:[0,5,10,15,30,60], width:null,
        thumbnails:null, backup:null, collapsed:null};
    for (const [key, options] of Object.entries(fields)) {
        const row = document.createElement("label");
        const input = document.createElement(options ? "select" : "input");
        input.name = key;
        const title = label(({refresh:"interval",backup:"keepBackup"})[key] || key);
        if (options) {
            for (const value of options) {
                const suffix = key === "refresh" ? " s" : key === "limit" ? "" : " min";
                const text = typeof value === "string" ? ({pl:"Polski",en:"English"})[value] || label(value)
                    : value ? value + suffix : label("off");
                input.add(new Option(text, value));
            }
        } else if (key === "width") {
            Object.assign(input,{type:"number",min:200,max:520,required:true});
        } else {
            input.type = "checkbox";
            input.checked = values[key];
            row.className = "check";
        }
        input.value = values[key];
        if (input.type === "checkbox") row.append(input, title);
        else row.append(title, input);
        choices.append(row);
    }
    element("preferences").elements.custom.value = values.custom;
}
element("settings").onclick = () => {
    fillSettings(prefs);
    element("options").showModal();
};
element("defaults").onclick = () => fillSettings(defaults);
async function savePreferences(values, panelOnly = false) {
    const button = element(panelOnly ? "togglePanel" : "saveSettings");
    if (button.disabled) return;
    button.disabled = element("settings").disabled = true;
    try {
        const raw = await cockpit.spawn(["/usr/bin/python3","-I","-B",
            "/usr/lib/cockpit-jellyfin-db-editor/diagnostics.py","--settings",JSON.stringify(values)],
            {superuser:false,err:"message"});
        applyPreferences(JSON.parse(raw));
        if (!panelOnly) {
            element("options").close();
            if (diagnostics) render({...diagnostics, service:{...diagnostics.service,state:serviceState}});
            if (lastPage) loadPage(0);
        }
    } catch (error) {
        element(element("options").open ? "settingsError" : "warning").textContent = describeError(error.message);
    } finally {
        button.disabled = element("settings").disabled = false;
    }
}
element("preferences").onsubmit = event => {
    event.preventDefault();
    const values = {...prefs};
    for (const input of event.target.elements) {
        if (input.name) values[input.name] = input.type === "checkbox" ? input.checked :
            typeof defaults[input.name] === "number" ? Number(input.value) : input.value.trim();
    }
    savePreferences(values);
};
element("togglePanel").onclick = () => savePreferences({...prefs, collapsed:!prefs.collapsed}, true);

function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
    const soon = prefs.warn > 0 && seconds <= prefs.warn * 60;
    element("editClock").hidden = !soon;
    for (const node of document.querySelectorAll(".clock")) {
        node.textContent = Math.floor(seconds/60) + ":" + String(seconds % 60).padStart(2,"0");
        node.parentElement.classList.toggle("soon", soon);
    }
}
for (const button of document.querySelectorAll(".extend"))
    button.onclick = () => loadPage(currentPage, {action:"extend"});

function showRows(id, rows) {
    const list = element(id);
    list.replaceChildren();
    for (const [name, value] of rows) {
        const term = document.createElement("dt");
        const description = document.createElement("dd");
        term.textContent = name;
        description.textContent = value ?? label("unknown");
        list.append(term, description);
    }
}

let admin = false;
let serviceState = "unknown";
let acting = false;
let transfer = null;
let archive = null;
let polling = false;
let accessProxy;
let servicePrompt = false;
let loginAccount = "";
let lastPage;
let uploading = false;
let jobRunning = false;
let jobTimer;
let jobRequest = 0;
let copySource = null;
let staleCopy = false;

function markStale() {
    if (!channel || customCopy) return;
    staleCopy = true;
    element("staleCopy").hidden = false;
    uploadControls();
}

function describeError(message) {
    const text = String(message || "");
    if (!text) return "";
    if (text.includes("Recovery incomplete")) return label("recoveryFailed");
    if (text.includes("Incompatible database schema")) return label("wrongSchema");
    if (/^Database (changed |replaced$)/.test(text)) return label("changedDuringWrite");
    if (/^Storage (changed|unavailable)/.test(text)) return label("storageConflict");
    if (/^(Dependent record|Record) changed: /.test(text))
        return label("recordConflict");
    if (text.includes("Repair preview changed")) return label("repairConflict");
    if (text.includes("Cleanup no longer matches")) return label("cleanupConflict");
    if (text.includes(".jfbackup")) return label("invalidPortable");
    if (/Backup list changed|Database replaced\. Reopen backups/.test(text)) return label("staleArchive");
    if (text.includes("Another operation is running")) return label("locked");
    if (/Invalid SQLite|standalone SQLite|Incomplete SQLite|Unexpected database length|no such table: BaseItems|Missing Jellyfin BaseItems/i.test(text))
        return label("invalidBackup");
    return /insufficient free space|no space left on device/i.test(text) ? label("noSpace") : label("failedEdit");
}

function bytes(size) {
    const unit = size >= 1073741824 ? "GiB" : size >= 1048576 ? "MiB" : size >= 1024 ? "KiB" : "B";
    return (size / ({GiB: 1073741824, MiB: 1048576, KiB: 1024, B: 1})[unit])
        .toLocaleString(polish ? "pl-PL" : "en-US", {maximumFractionDigits: 2}) + " " + unit;
}

async function checkJob() {
    clearTimeout(jobTimer);
    const request = ++jobRequest;
    if (!admin) return;
    try {
        const copy = channel, snapshot = archive;
        const args = ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/admin.py", "status"];
        if (snapshot) args.push("archives");
        const job = JSON.parse(await cockpit.spawn(args,
            {superuser: "require", err: "message"}));
        if (request !== jobRequest || !admin) return;
        jobRunning = Boolean(job.running);
        if (job.state) showState(job.state);
        if (!jobRunning && copy === channel && copySource && job.source && job.source !== copySource) markStale();
        if (!acting && snapshot && snapshot === archive && job.revision &&
            (job.revision !== snapshot.revision || job.source !== snapshot.source)) {
            hideBackups();
            element("serviceMessage").setAttribute("role", "alert");
            element("serviceMessage").textContent = label("staleArchive");
        }
        element("operation").hidden = !job.phase;
        if (job.phase) {
            const result = jobRunning ? "active" : job.phase === "completed" ? "ok" : "check";
            element("operation").dataset.result = result;
            element("phase").textContent = [jobRunning ? "" : label("lastJob"), job.action && label(job.action), label(job.phase)]
                .filter(Boolean).join(" · ");
            element("operationInfo").textContent = [
                [job.updated && new Date(job.updated * 1000).toLocaleString(), job.actor, job.uploaded || job.restored].filter(Boolean).join(" · "),
                describeError(job.reason), job.safety].filter(Boolean).join("\n");
            element("activity").hidden = !jobRunning;
        }
        serviceControls();
    } catch {
        if (request !== jobRequest || !admin) return;
        element("operation").hidden = false;
        element("operation").dataset.result = "check";
        element("phase").textContent = label("disconnectedJob");
        element("operationInfo").textContent = "";
        element("activity").hidden = true;
    } finally {
        if (admin && request === jobRequest && (jobRunning || acting)) jobTimer = setTimeout(checkJob, 2500);
    }
}

function uploadControls() {
    element("upload").disabled = staleCopy || !!customCopy || !lastPage?.dirty || !admin || acting || uploading || jobRunning ||
        !["active", "inactive"].includes(serviceState) || element("browser").getAttribute("aria-busy") === "true";
    element("upload").title = label(staleCopy ? "stale" : customCopy ? "customCopy" : admin ? "uploadInfo" : "limited");
}

function serviceControls() {
    renderUpdate();
    uploadControls();
    element("access").textContent = admin ? "ADMIN" : "USER";
    element("access").dataset.admin = String(admin);
    element("accessHint").textContent = label(admin ? "adminInfo" : "limited");
    const blocked = acting || !admin || jobRunning;
    element("start").disabled = blocked || !["inactive", "failed"].includes(serviceState);
    element("stop").disabled = blocked || serviceState !== "active";
    element("backup").disabled = blocked || !["active", "inactive"].includes(serviceState);
    element("list").disabled = blocked;
    element("importBackup").disabled = element("keep").disabled = blocked;
    element("retention").disabled = blocked || !archive?.revision || Number(element("keep").value) === archive.keep;
    element("history").disabled = !admin || acting;
    element("compareDB").disabled = blocked || element("left").value === element("right").value;
    for (const button of element("backups").querySelectorAll("button")) {
        button.disabled = button.dataset.delete || button.dataset.download ? blocked : !archive?.source || element("backup").disabled;
    }
    if (!admin) {
        transfer?.close("terminated");
        transfer = null;
        hideBackups();
        element("adminReport").close();
        element("reportBody").replaceChildren();
    }
}

function syncAccess() {
    const wasAdmin = admin;
    const current = accessProxy?.Current;
    admin = Boolean(accessProxy?.valid && typeof current === "string" && current && !["none", "init"].includes(current));
    if (!admin && servicePrompt) {
        element("decision").close();
        servicePrompt = false;
    }
    if (!admin) {
        if (snapshotJob) resetLibrary("walAccess");
        clearTimeout(jobTimer);
        jobRequest++;
        jobRunning = false;
        element("operation").hidden = true;
        element("operationInfo").textContent = "";
    } else if (!wasAdmin) checkJob();
    serviceControls();
}

function observeAccess() {
    try {
        const bus = cockpit.dbus(null, {bus: "internal"});
        accessProxy = bus.proxy("cockpit.Superuser", "/superuser");
        accessProxy.addEventListener("changed", syncAccess);
        bus.addEventListener("close", () => { accessProxy = null; syncAccess(); });
        accessProxy.wait(syncAccess);
    } catch {
        accessProxy = null;
    }
    syncAccess();
}

function showState(state) {
    serviceState = state;
    for (const id of ["state", "summary-state"]) {
        element(id).dataset.state = state;
        element(id).textContent = label(state);
    }
    serviceControls();
}

async function pollService() {
    if (!prefs.refresh || polling || acting || document.hidden || !cockpit.dbus || element("refresh").disabled) return;
    polling = true;
    try {
        if (admin) {
            if (!jobRunning) await checkJob();
            return;
        }
        const result = await cockpit.spawn(["/usr/bin/systemctl", "show", "jellyfin.service",
            "--property=LoadState,ActiveState", "--no-pager"], {superuser: false, err: "message"});
        const state = Object.fromEntries(result.trim().split("\n").map(line => line.split("=")));
        if (!acting) showState(state.LoadState === "loaded" ? state.ActiveState : state.LoadState || "unknown");
    } catch {
        if (!acting) showState("unknown");
    } finally {
        polling = false;
    }
}

function hideBackups() {
    archive = null;
    element("archives").hidden = true;
    element("list").setAttribute("aria-expanded", "false");
    element("backups").replaceChildren();
    element("left").replaceChildren();
    element("right").replaceChildren();
}

function showBackups(result) {
    if (!admin) return;
    archive = result;
    const rows = result.backups;
    element("archiveStats").textContent = rows.length + " · " + bytes(rows.reduce((size,r) => size+r.size, 0));
    element("keep").replaceChildren(...Array.from({length:11}, (_,n) => new Option(n || label("unlimited"),n)));
    element("keep").value = result.keep ?? 10;
    element("automaticCount").textContent = label("automatic") + " · " + rows.filter(isAutomatic).length;
    element("archives").hidden = false;
    element("list").setAttribute("aria-expanded", "true");
    const list = element("backups");
    list.replaceChildren();
    element("sources").hidden = !rows.length;
    for (const id of ["left", "right"]) {
        const options = rows.map(r => new Option(new Date(r.time * 1000).toLocaleString() + " · " +
            label(r.kind === "upload" ? "uploadSafety" : r.kind || "legacy"), r.name));
        if (id === "right") options.unshift(new Option(label("current"), "current"));
        element(id).replaceChildren(...options);
    }
    if (!rows.length) list.textContent = label("noBackups");
    for (const row of rows) {
        const article = document.createElement("article");
        const text = document.createElement("div");
        const date = new Date(row.time * 1000).toLocaleString();
        const kind = label(row.kind === "upload" ? "uploadSafety" : row.kind || "legacy");
        text.textContent = kind + " · " + date + " · " + bytes(row.size) + " · " + (row.actor || "—");
        const filename = document.createElement("small");
        filename.textContent = row.name;
        text.append(filename);
        const button = document.createElement("button");
        button.textContent = label("restore");
        button.className = "danger";
        button.onclick = () => {
            servicePrompt = true;
            decide(label("restore") + " · " + date + "?", row.name + "\n\n" + label("restoreInfo"),
                label("restore"), () => runAction("restore", row.name, result));
        };
        const remove = document.createElement("button");
        remove.className = "danger";
        remove.dataset.delete = "true";
        remove.textContent = label("deleteBackup");
        remove.onclick = () => {
            servicePrompt = true;
            const info = [kind, row.name, label("deleteInfo"), rows.length === 1 && label("lastBackup")];
            decide(label("deleteBackup") + " · " + date + "?", info.filter(Boolean).join("\n"),
                label("deleteBackup"), () => runAction("deleteBackup", row.name, result));
        };
        const actions = document.createElement("div");
        actions.className = "actions";
        const download = document.createElement("button");
        download.textContent = label("downloadBackup");
        download.dataset.download = "true";
        download.onclick = () => {
            servicePrompt = true;
            decide(label("downloadBackup") + " · " + bytes(row.size), row.name + "\n\n" + label("downloadNote"),
                label("downloadBackup"), () => transferBackup(row, false));
        };
        const portable = document.createElement("button");
        portable.dataset.download = "portable";
        portable.textContent = label("downloadPortable");
        portable.onclick = () => {
            servicePrompt = true;
            const file = {...row, portable:true, size:row.size + 64};
            decide(label("downloadPortable") + " · " + bytes(file.size), row.name + "\n\n" + label("downloadNote"),
                label("downloadPortable"), () => transferBackup(file, false));
        };
        actions.append(button, download, portable, remove);
        article.append(text, actions);
        list.append(article);
    }
}

function isAutomatic(row) {
    return row.kind === "upload" || row.kind === "safety";
}

function retentionSummary(result) {
    return (result?.removed ? " · " + label("removed") + " " + result.removed : "") +
        (result?.failed ? " · " + label("pruneFailed") + " " + result.failed : "");
}

element("keep").onchange = serviceControls;
element("retention").onclick = () => {
    if (!archive || !admin || acting) return;
    const keep = Number(element("keep").value);
    const revision = archive.revision;
    const expired = keep ? archive.backups.filter(isAutomatic).slice(keep) : [];
    servicePrompt = true;
    decide(label("retain") + " · " + (keep || label("unlimited")),
        label("retentionNote") + "\n\n" + label("pruning") + " · " + expired.length +
        " (" + bytes(expired.reduce((size,r) => size+r.size, 0)) + ")",
        label("retention"), () => runAction("retention", {keep, revision}));
};

element("importBackup").onclick = () => element("backupFile").click();
element("backupFile").onchange = event => {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file || !admin || acting) return;
    servicePrompt = true;
    decide(label("importBackup") + " · " + bytes(file.size), file.name + "\n\n" + label("importNote"),
        label("importBackup"), () => transferBackup(file, true));
};

async function transferBackup(file, importing) {
    syncAccess();
    if (!admin || acting || jobRunning) return;
    const action = importing ? "importBackup" : "downloadBackup";
    const progress = element("transferProgress");
    const message = element("serviceMessage");
    const parts = [], pendingBytes = [];
    let buffered = 0;
    let position = 0, reply = "", readError;
    acting = true;
    serviceControls();
    progress.hidden = false;
    progress.max = file.size || 1;
    progress.value = 0;
    message.setAttribute("role","status");
    message.textContent = label(action) + " · " + bytes(file.size);
    try {
        const proc = cockpit.spawn(["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/admin.py",
            action, loginAccount, importing ? String(file.size) : file.name,
            file.portable || (importing && /\.jfbackup$/i.test(file.name)) ? "jfbackup" : "sqlite"],
            {superuser:"require", binary:true, err:"message"});
        transfer = proc;
        const sendBlock = async () => {
            try {
                const data = new Uint8Array(await file.slice(position, position + 1048576).arrayBuffer());
                if (transfer !== proc || !admin) return;
                if (!data.length) throw Error(label("transferFailed"));
                position += data.length;
                for (let i=0; i<data.length; i+=65536) {
                    proc.input(data.slice(i, i+65536), position < file.size || i+65536 < data.length);
                }
                progress.value = position;
                if (position === file.size) message.textContent = label("validating");
            } catch (error) {
                readError = error;
                proc.close("terminated");
            }
        };
        proc.stream(chunk => {
            if (transfer !== proc || !admin) return;
            if (importing) {
                if (chunk.length === 1 && chunk[0] === 62) sendBlock();
                else reply += new TextDecoder().decode(new Uint8Array(chunk));
            } else {
                position += chunk.length;
                pendingBytes.push(new Uint8Array(chunk));
                buffered += chunk.length;
                if (buffered >= 4194304 || position === file.size) {
                    parts.push(new Blob(pendingBytes));
                    pendingBytes.length = 0;
                    buffered = 0;
                }
                progress.value = position;
            }
        });
        await proc;
        if (transfer !== proc || !admin) return;
        if (position !== file.size) throw Error(label("transferFailed"));
        if (importing) {
            const result = JSON.parse(reply);
            if (result.size !== file.size) throw Error(label("transferFailed"));
            showBackups(result);
            message.textContent = label("imported") + " · " + result.path;
        } else {
            const link = document.createElement("a");
            const blob = new Blob(parts, {type:"application/octet-stream"});
            if (blob.size !== file.size) throw Error(label("transferFailed"));
            link.href = URL.createObjectURL(blob);
            link.download = file.portable ? file.name.replace(/\.db$/, ".jfbackup") : file.name;
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 60000);
            message.textContent = label("downloadReady") + " · " + link.download;
        }
    } catch (error) {
        message.setAttribute("role","alert");
        message.textContent = label("transferFailed") + " " + describeError((readError || error).message);
    } finally {
        transfer = null;
        progress.hidden = true;
        acting = false;
        serviceControls();
    }
}

let cursors = [0];
function showReport(action, result, page = 0) {
    const body = element("reportBody");
    body.replaceChildren();
    const add = (parent, tag, value) => {
        const node = document.createElement(tag);
        node.textContent = value;
        parent.append(node);
        return node;
    };
    element("reportTitle").textContent = label(action === "history" ? action : "compareDB");
    if (action === "history") {
        add(body, "p", label("historyInfo"));
        const pager = add(body, "div", "");
        pager.id = "historyPager";
        const prev = add(pager, "button", label("prev"));
        prev.disabled = !page;
        prev.onclick = () => runAction("history", page - 1);
        add(pager, "strong", String(page + 1));
        const next = add(pager, "button", label("next"));
        next.disabled = !result.cursor;
        cursors[page + 1] = result.cursor;
        next.onclick = () => runAction("history", page + 1);
        if (!result.history.length) add(body, "p", label("empty"));
        for (const entry of result.history) {
            const section = document.createElement("section");
            add(section, "strong", [label(entry.action), entry.repair && repairUI.title(), entry.cleanup && label("orphans"),
                label(entry.phase), entry.actor || "—"].filter(Boolean).join(" · "));
            add(section, "p", [new Date(entry.updated * 1000).toLocaleString(), entry.uploaded && label("dirty") + " " + entry.uploaded,
                entry.restored, entry.path, entry.deleted, entry.safety,
                entry.action === "retention" && entry.keep != null && label("retain") + " · " + (entry.keep || label("unlimited")),
                retentionSummary(entry.retention || entry), describeError(entry.reason)].filter(Boolean).join("\n"));
            body.append(section);
        }
    } else {
        add(body, "p", element("left").value + " → " +
            (element("right").value === "current" ? label("current") : element("right").value));
        add(body, "strong", Object.entries(result.counts).map(([k, v]) => label(k) + " " + v).join(" · "));
        add(body, "p", label("comparisonScope"));
        for (const row of result.rows) {
            const section = document.createElement("section");
            add(section, "strong", label(row.change) + " · " + (row.name || "—"));
            add(section, "p", row.id);
            for (const [field, values] of Object.entries(row.fields)) {
                add(section, "strong", label(field));
                if (row.change !== "added") add(section, "del", "− " + (values[0] || "—"));
                if (row.change !== "removed") add(section, "ins", "+ " + (values[1] || "—"));
            }
            body.append(section);
        }
    }
    if (!element("adminReport").open) element("adminReport").showModal();
    element("adminReport").scrollTop = 0;
}

async function uploadChanges(plan) {
    syncAccess();
    if (element("upload").disabled || !channel) return;
    const activeCopy = channel;
    const message = element("serviceMessage");
    const report = (text, error) => {
        message.setAttribute("role", error ? "alert" : "status");
        message.textContent = text;
        element("warning").textContent = error ? text : "";
        element("notice").textContent = text;
    };
    uploading = acting = true;
    busy(true);
    serviceControls();
    report(label("uploading"), false);
    jobTimer = setTimeout(checkJob, 1200);
    try {
        const proc = cockpit.spawn(
            ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/admin.py", "upload", loginAccount],
            {superuser: "require", err: "message"});
        const raw = JSON.stringify(plan);
        for (let i = 0; i < raw.length;) {
            let end = Math.min(i + 32768, raw.length);
            if (end < raw.length && /[\uD800-\uDBFF]/.test(raw[end - 1])) end--;
            proc.input(raw.slice(i, end), end < raw.length);
            i = end;
        }
        const result = JSON.parse(await proc);
        if (result.busy) return report(label("locked"), true);
        if (result.state) showState(result.state);
        hideBackups();
        const safety = result.safety ? " · " + label("uploadSafety") + " · " + result.safety : "";
        if (result.uploaded === (plan.repair?.total || plan.cleanup?.total || plan.changes.length)) {
            if (channel === activeCopy) resetLibrary();
            report(label("uploaded") + " · " + result.uploaded + safety + retentionSummary(result.retention), !!result.retention?.failed);
        } else {
            const reason = result.conflict ? "uploadConflict" : result.rolledBack ? "uploadRolledBack" : "uploadFailed";
            if (channel === activeCopy && result.reason === "Database replaced") markStale();
            report(label(reason) + " " + describeError(result.reason) + safety, true);
        }
    } catch (error) {
        report(label("disconnectedJob") + " " + describeError(error.message), true);
    } finally {
        uploading = acting = false;
        checkJob();
        busy(false);
        if (channel === activeCopy && lastPage) renderPage(lastPage);
        serviceControls();
        await refresh();
    }
}

async function runAction(action, name, snapshot) {
    if (snapshot && snapshot !== archive) {
        element("serviceMessage").textContent = label("staleArchive");
        return;
    }
    const paging = action === "history" && name !== undefined;
    syncAccess();
    const control = {restore: "backup", deleteBackup: "list", compare:"compareDB"}[action] || action;
    if (!admin || acting || element(control).disabled) return;
    acting = true;
    serviceControls();
    const message = element(paging ? "historyStatus" : "serviceMessage");
    message.setAttribute("role", "status");
    message.textContent = label(action) + "…";
    if (action === "restore") jobTimer = setTimeout(checkJob, 1200);
    try {
        const args = ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/admin.py", action];
        if (["backup", "restore", "start", "stop"].includes(action)) args.push(loginAccount);
        if (action === "restore" || action === "deleteBackup") args.push(name);
        if (action === "restore") args.push(snapshot.revision, snapshot.source);
        if (action === "deleteBackup") args.push(loginAccount, snapshot.revision);
        if (action === "retention") args.push(loginAccount, String(name.keep), name.revision);
        if (action === "history") args.push(String(cursors[name || 0]));
        if (action === "compare") args.push(element("left").value, element("right").value);
        const result = JSON.parse(await cockpit.spawn(args, {superuser: "require", err: "message"}));
        if (result.busy) {
            message.setAttribute("role", "alert");
            message.textContent = label("locked");
            return;
        }
        if (result.state) showState(result.state);
        if (action === "history" || action === "compare") {
            if (admin && (!paging || element("adminReport").open)) showReport(action, result, name);
            message.textContent = "";
            return;
        }
        if (action === "retention") {
            showBackups(result);
            message.textContent = label("retentionSaved") + retentionSummary(result);
            if (result.failed) message.setAttribute("role","alert");
            return;
        }
        if (action === "list" || action === "deleteBackup") {
            showBackups(result);
            message.textContent = result.deleted ? label("deletedBackup") + " · " + result.deleted : "";
            return;
        }
        if (action === "restore" || action === "backup") hideBackups();
        if (action === "restore") {
            message.setAttribute("role", result.aborted ? "alert" : "status");
            message.textContent = [label(result.rolledBack ? "rolledBack" : result.aborted ? "aborted" : "restored"),
                describeError(result.reason) || result.restored, result.safety && label("safety") + " · " + result.safety].filter(Boolean).join(" · ");
            if (result.restored || result.reason === "Database replaced") markStale();
            return;
        }
        message.textContent = result.path ? label("verified") + " · " + result.path + " · " +
            bytes(result.size) : "Jellyfin · " + label(result.state);
    } catch (error) {
        message.setAttribute("role", "alert");
        const detail = describeError(error.message);
        if (detail === label("staleArchive")) hideBackups();
        message.textContent = detail === label("staleArchive") ? detail :
            label(action === "restore" ? "disconnectedJob" : "serviceFailed") + " " + detail;
    } finally {
        acting = false;
        if (action === "restore") checkJob();
        serviceControls();
        if (action !== "history") await refresh();
    }
}

function render(data) {
    const {service, database} = data;
    if (!configured || loginAccount !== data.account) applyPreferences({...defaults, ...data.settings});
    diagnostics = data;
    loginAccount = data.account;
    showState(service.state);
    showRows("overview", [
        [label("account"), data.account],
        [label("database"), label(database.state)],
        [label("path"), database.path],
        ...(database.state === "found" ? [[label("read"), label(database.read ? "yes" : "no")]] : []),
    ]);
    showRows("service", [
        [label("server"), data.version],
        [label("serviceUser"), service.user || label("unknown")],
        [label("account"), data.account],
        [label("permissions"), (data.uid === 0 ? "root" : label("user")) + " (UID " + data.uid + ")"],
    ]);
    const rows = [
        [label("path"), database.path],
        [label("source"), label(database.source)],
        [label("file"), label(database.state)],
    ];
    if (database.state === "found") {
        rows.push([label("size"), bytes(database.size) + " (" + database.size.toLocaleString() + " B)"]);
        for (const field of ["read", "write", "directory"]) {
            rows.push([label(field), label(database[field] ? "yes" : "no")]);
        }
    }
    showRows("database", rows);
    showRows("volumes", data.mounts?.length
        ? data.mounts.map(row => [row.target, row.fstype])
        : [[label("filesystem"), label("unknown")]]);
}

function setStatus(message, role = "status") {
    for (const id of ["status", "detail-status"]) {
        element(id).setAttribute("role", role);
        element(id).textContent = message;
    }
}

async function refresh() {
    if (element("refresh").disabled) return;
    element("refresh").disabled = element("recheck").disabled = true;
    setStatus(label("checking"));
    try {
        const output = await cockpit.spawn(
            ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/diagnostics.py"],
            {superuser: false, err: "message"}
        );
        render(JSON.parse(output));
        element("summary").hidden = element("report").hidden = false;
        setStatus(label("updated") + " · " + new Date().toLocaleTimeString());
    } catch (error) {
        element("summary").hidden = element("report").hidden = true;
        setStatus(label("error") + " " + describeError(error.message), "alert");
    } finally {
        element("refresh").disabled = element("recheck").disabled = false;
    }
}

element("refresh").addEventListener("click", () => { refresh(); checkJob(); });
element("recheck").addEventListener("click", refresh);
element("diagnostics").addEventListener("click", () => element("details").showModal());
element("list").onclick = () => element("archives").hidden ? runAction("list") : hideBackups();
element("history").onclick = () => {
    cursors = [0];
    element("historyStatus").textContent = "";
    runAction("history");
};
element("compareDB").onclick = () => runAction("compare");
element("adminReport").addEventListener("close", () => {
    element("historyStatus").textContent = "";
    element("reportBody").replaceChildren();
    cursors = [0];
});
element("left").onchange = element("right").onchange = serviceControls;
for (const action of ["start", "stop", "backup"]) {
    element(action).onclick = () => {
        servicePrompt = true;
        decide(label(action), label(action + "Info"), label(action), () => runAction(action));
    };
}
element("decision").addEventListener("close", () => { servicePrompt = false; });
let channel = null;
let snapshotJob = null;
let currentPage = 0;
let filters = {};
const updateHelper = ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/updates.py"];
let updateState, updateTimer, updateMessage = "", updating = false, checking = false;
function updateBlocked() {
    return !!(channel || acting || jobRunning || transfer || uploading || element("browser").getAttribute("aria-busy") === "true");
}
function renderUpdate() {
    const s = updateState, available = s?.available && updateMessage !== "updateDone";
    const blocked = updateBlocked();
    element("updates").textContent = label("updates") + (available ? " ↑ " + s.latest : "");
    element("autoUpdate").disabled = checking || updating || !s;
    element("autoUpdate").checked = s?.enabled ?? true;
    element("checkUpdate").disabled = checking || updating;
    element("installUpdate").hidden = !available;
    element("installUpdate").disabled = !admin || checking || updating || blocked;
    element("reloadUpdate").hidden = updateMessage !== "updateDone";
    element("reloadUpdate").disabled = blocked;
    const reason = available && (!admin ? "limited" : blocked ? "updateWait" : "");
    const message = updateMessage || (s?.error ? "updateError" : available ? "updateAvailable" : s?.latest ? "currentUpdate" : "");
    element("updateStatus").textContent = [message && label(message), available && s.latest,
        !updating && reason && label(reason), s?.last && new Date(s.last * 1000).toLocaleString()].filter(Boolean).join(" · ");
    element("releaseDetails").hidden = !available || !s.notes;
    if (element("releaseNotes").textContent !== (s?.notes || "")) element("releaseNotes").textContent = s?.notes || "";
}
async function checkUpdate(action) {
    if (checking || updating) return;
    clearTimeout(updateTimer);
    checking = true;
    updateMessage = "checkingUpdate";
    renderUpdate();
    try {
        updateState = JSON.parse(await cockpit.spawn([...updateHelper, action], {err:"message"}));
        updateMessage = updateState.current !== element("version").textContent ? "updateDone" : "";
    } catch { updateMessage = "updateError"; }
    finally {
        checking = false;
        renderUpdate();
        if (updateState?.enabled !== false && updateMessage !== "updateDone")
            updateTimer = setTimeout(() => checkUpdate("auto"), updateMessage ? 3600000 : (updateState.nextCheck || 86400) * 1000);
    }
}
async function installUpdate(target) {
    if (!admin || updating || checking || updateBlocked() || target !== updateState || !target.available) return;
    updating = acting = true;
    updateMessage = "installingUpdate";
    serviceControls();
    element("browser").inert = true;
    try {
        const result = JSON.parse(await cockpit.spawn([...updateHelper, "install", target.latest, target.digest],
            {superuser:"require", err:"message"}));
        updateMessage = result.busy ? "updateWait" : result.installed === target.latest ? "updateDone" : "updateFailed";
    } catch { updateMessage = "updateFailed"; }
    finally {
        updating = acting = false;
        element("browser").inert = false;
        serviceControls();
    }
}
element("updates").onclick = () => {
    const panel = element("updatePanel");
    panel.hidden = !panel.hidden;
    element("updates").setAttribute("aria-expanded", String(!panel.hidden));
    renderUpdate();
};
element("checkUpdate").onclick = () => checkUpdate("check");
element("autoUpdate").onchange = e => checkUpdate(e.target.checked ? "enable" : "disable");
element("installUpdate").onclick = () => {
    const target = updateState;
    decide(label("installUpdate") + " " + target.latest, label("updatePrompt"), label("installUpdate"), () => installUpdate(target));
};
element("reloadUpdate").onclick = () => { if (!updateBlocked()) window.location.reload(); };
translate();
observeAccess();
document.addEventListener("visibilitychange", pollService);
refresh();
checkUpdate("auto");

function busy(value) {
    element("settings").disabled = value || !configured;
    for (const button of document.querySelectorAll(".extend")) button.disabled = value;
    element("context").hidden = true;
    for (const control of document.querySelectorAll("#tools button, #checks button, #editForm button, #pageCheck, #items input, #earlier, #later, #release")) {
        control.disabled = value;
    }
    for (const control of element("filters").elements) control.disabled = value;
    for (const control of document.querySelectorAll("aside button, aside select, .title")) {
        control.disabled = value;
    }
    element("browser").setAttribute("aria-busy", String(value));
    renderUpdate();
    if (value) element("prev").disabled = element("next").disabled = true;
}

function resetLibrary(reason = "hint", detail = "") {
    const pending = snapshotJob;
    snapshotJob = null;
    pending?.close("terminated");
    copySource = null;
    staleCopy = false;
    element("staleCopy").hidden = true;
    clearInterval(clockTimer);
    clockTimer = null;
    customCopy = "";
    element("sessionBar").hidden = true;
    busy(false);
    lastPage = null;
    selected.clear();
    draft = null;
    element("release").disabled = false;
    element("tools").hidden = element("context").hidden = true;
    element("warning").textContent = "";
    repairUI.close();
    for (const id of ["comparison", "decision", "sqlDialog", "inspection"]) element(id).close();
    element("inspectionRows").replaceChildren();
    element("clean").onclick = null;
    element("sqlOutput").replaceChildren();
    for (const id of ["inputs", "diff"]) element(id).replaceChildren();
    const previous = channel;
    channel = null;
    renderUpdate();
    previous?.close("terminated");
    element("browser").hidden = element("release").hidden = true;
    element("open").hidden = false;
    element("items").replaceChildren();
    element("record").close();
    element("poster").removeAttribute("src");
    for (const id of ["cards", "fields", "collection", "selection"]) element(id).replaceChildren();
    element("query").value = "";
    element("media").replaceChildren();
    element("notice").setAttribute("role", reason === "hint" ? "status" : "alert");
    element("notice").textContent = label(reason) + (detail ? " " + detail : "");
}

function showCards(data) {
    const list = element("cards");
    const scroll = list.scrollTop;
    const changed = list.dataset.offset !== String(data.offset);
    list.dataset.offset = String(data.offset);
    list.replaceChildren(...data.cards.map(card => {
        const button = document.createElement("button");
        button.setAttribute("aria-pressed", String(filters.group === card.id));
        const art = document.createElement(card.image ? "img" : "span");
        if (card.image) {
            art.alt = "";
            art.src = "data:image/jpeg;base64," + card.image;
        } else {
            art.className = "placeholder";
            art.textContent = card.name[0] || "·";
        }
        const title = document.createElement("span");
        title.textContent = (card.name || "—") + (card.year ? " (" + card.year + ")" : "");
        title.append(document.createElement("br"));
        const kind = document.createElement("small");
        kind.textContent = card.kind;
        title.append(kind);
        button.append(art, title);
        button.oncontextmenu = event => {
            event.preventDefault();
            if (button.disabled) return;
            const menu = element("context");
            menu.textContent = label(card.kind === "Series" ? "removeGroup" : "removeOne");
            menu.hidden = false;
            menu.style.left = Math.max(0, Math.min(event.clientX, innerWidth - menu.offsetWidth)) + "px";
            menu.style.top = Math.max(0, Math.min(event.clientY, innerHeight - menu.offsetHeight)) + "px";
            menu.onclick = () => preview([card.id]);
            menu.focus();
        };
        button.onclick = () => {
            selected.clear();
            filters.group = card.id;
            filters.type = "";
            filters.whole = true;
            loadPage(0);
        };
        return button;
    }));
    list.scrollTop = changed ? 0 : scroll;
    filters.offset = data.offset;
    element("range").textContent = data.groups ? (data.offset + 1) + "–" +
        (data.offset + data.cards.length) + " / " + data.groups : "0";
    element("back").disabled = !data.offset;
    element("more").disabled = data.offset + data.cards.length >= data.groups;
}

function showItem(row) {
    const tr = document.createElement("tr");
    const title = document.createElement("button");
    title.className = "title";
    title.textContent = row.name || "—";
    const box = document.createElement("input");
    box.type = "checkbox";
    box.value = row.id;
    box.setAttribute("aria-label", row.name || row.id);
    box.checked = selected.has(row.id);
    box.onclick = event => event.stopPropagation();
    box.onchange = () => {
        if (box.checked) selected.add(row.id);
        else selected.delete(row.id);
        updateTools();
    };
    tr.insertCell().append(box, title);
    tr.onclick = () => {
        if (!title.disabled && (document.activeElement === title || !window.getSelection()?.toString())) {
            loadPage(currentPage, {detail: row.id});
        }
    };
    const season = row.season == null ? "" : " S" + String(row.season).padStart(2, "0");
    const ep = row.kind === "Episode" && row.number != null ? " E" + String(row.number).padStart(2, "0") : "";
    tr.insertCell().textContent = row.kind + season + ep;
    const path = tr.insertCell();
    path.dataset.state = row.state;
    path.textContent = row.path || "—";
    path.title = label(row.state);
    for (const issue of [...row.issues, ...(row.state === "found" ? [] : [row.state])]) {
        const text = document.createElement("span");
        text.className = "issue";
        text.textContent = label(issue);
        path.append(text);
    }
    return tr;
}

let selected = new Set();
let draft = null;
const pageCheck = element("pageCheck");
pageCheck.title = label("pageCheck");
pageCheck.setAttribute("aria-label", pageCheck.title);

function updateTools() {
    uploadControls();
    element("dirty").textContent = (lastPage.repairPending ? repairUI.title() : label("dirty")) + " · " + lastPage.dirty;
    element("undo").disabled = !lastPage.undo;
    element("compare").disabled = !lastPage.dirty;
    element("script").disabled = !lastPage.dirty || !!lastPage.repairPending;
    element("runSQL").disabled = false;
    element("clear").disabled = element("remove").disabled = !selected.size;
    element("remove").textContent = label("remove") + " (" + selected.size + ")";
    const boxes = element("items").querySelectorAll("input");
    let checked = 0;
    for (const box of boxes) {
        box.checked = selected.has(box.value);
        if (box.checked) checked++;
    }
    pageCheck.disabled = !boxes.length;
    pageCheck.checked = !!checked && checked === boxes.length;
    pageCheck.indeterminate = !!checked && checked < boxes.length;
}

element("keepBackup").onchange = () => { element("noBackup").hidden = element("keepBackup").checked; };
function decide(question, description, button, callback, offerBackup = false) {
    element("backupChoice").hidden = !offerBackup;
    element("keepBackup").checked = prefs.backup;
    element("noBackup").hidden = !offerBackup || prefs.backup;
    element("question").textContent = question;
    element("explain").textContent = description;
    element("confirm").textContent = button;
    element("confirm").onclick = () => {
        element("decision").close();
        callback();
    };
    element("decision").showModal();
}

function preview(ids) {
    if (ids.length) loadPage(currentPage, {action: "preview", ids});
}

function showForm(record) {
    draft = record;
    element("editError").textContent = "";
    const keys = ["Name", "OriginalTitle", "SortName", "ProductionYear", "ParentIndexNumber", "IndexNumber", "Overview"];
    element("inputs").replaceChildren();
    for (const key of keys) {
        if (!(key in record)) continue;
        const field = document.createElement("label");
        field.textContent = label(key);
        const input = document.createElement(key === "Overview" ? "textarea" : "input");
        input.name = key;
        if (key === "Overview") {
            field.className = "wide";
            input.rows = 5;
            input.maxLength = 32000;
        } else if (key.endsWith("Number") || key === "ProductionYear") {
            input.type = "number";
            input.min = 0;
            input.max = key === "ProductionYear" ? 9999 : 1000000;
        } else {
            input.required = key === "Name";
            input.maxLength = 500;
        }
        input.value = record[key] ?? "";
        field.append(input);
        element("inputs").append(field);
    }
    showRows("fields", Object.entries(record).filter(([key, value]) => !keys.includes(key) && value != null));
}

function edits() {
    return Object.fromEntries([...new FormData(element("editForm"))]
        .filter(([key, value]) => value !== String(draft[key] ?? "").replaceAll("\r\n", "\n")));
}

element("editForm").onsubmit = event => {
    event.preventDefault();
    const fields = edits();
    if (!Object.keys(fields).length) return element("record").close();
    loadPage(currentPage, {action: "edit", uid: draft.Id, fields});
};
element("removeOne").onclick = () => preview([draft.Id]);
function closeDraft(event) {
    if (!draft || !Object.keys(edits()).length) return;
    event.preventDefault();
    decide(label("discard"), label("draftInfo"), label("close"), () => element("record").close());
}
element("record").addEventListener("cancel", closeDraft);
element("record").querySelector("form[method=dialog]").addEventListener("submit", closeDraft);
pageCheck.onchange = () => {
    for (const row of lastPage.rows) {
        if (pageCheck.checked) selected.add(row.id);
        else selected.delete(row.id);
    }
    updateTools();
};
element("clear").onclick = () => { selected.clear(); updateTools(); };
element("pick").onclick = () => loadPage(currentPage, {action: "select"});
element("remove").onclick = () => preview([...selected]);
element("undo").onclick = () => loadPage(currentPage, {action: "undo"});
element("compare").onclick = () => loadPage(currentPage, {action: "compare"});
for (const id of ["script", "runSQL"]) {
    element(id).onclick = () => {
        element("script").disabled = element("runSQL").disabled = true;
        element("sqlNotice").textContent = "…";
        element("download").hidden = true;
        loadPage(currentPage, {action: id === "script" ? "script" : "sql", sql: element("statement").value});
    };
}
element("download").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([element("sqlOutput").textContent], {type:"application/sql"}));
    link.download = "jellyfin-changes.sql";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};
function showSQL(result) {
    const output = element("sqlOutput");
    output.replaceChildren();
    const notice = element("sqlNotice");
    notice.setAttribute("role", result.error ? "alert" : "status");
    if (result.error) {
        notice.textContent = result.error;
        return;
    }
    if (result.script) {
        notice.textContent = label("scriptInfo");
        const code = document.createElement("pre");
        code.textContent = result.script;
        output.append(code);
        element("download").hidden = false;
        return;
    }
    notice.textContent = label("rowsShown") + " · " + result.rows.length +
        (result.limited ? " · " + label("truncated") : "");
    const table = document.createElement("table");
    const header = table.createTHead().insertRow();
    for (const column of result.columns) {
        const th = document.createElement("th");
        th.textContent = column;
        header.append(th);
    }
    const body = table.createTBody();
    for (const row of result.rows) {
        const tr = body.insertRow();
        for (const value of row) tr.insertCell().textContent = value;
    }
    output.append(table);
}
element("upload").onclick = () => loadPage(currentPage, {action: "prepareUpload"});
document.addEventListener("pointerdown", e => {
    if (e.target !== element("context")) element("context").hidden = true;
});
document.addEventListener("keydown", e => {
    if (e.key === "Escape") element("context").hidden = true;
});
window.addEventListener("beforeunload", e => {
    if (lastPage?.dirty || (element("record").open && Object.keys(edits()).length)) {
        e.preventDefault();
        e.returnValue = "";
    }
});

element("disks").onclick = () => loadPage(currentPage, {action:"disks"});
element("orphans").onclick = () => loadPage(currentPage, {action:"orphans"});
function inspectResults(data) {
    const report = data.orphans;
    const button = element("clean");
    const dialog = element("inspection");
    button.hidden = !report?.total || !!data.review;
    button.onclick = null;
    if (report) {
        const title = label("orphans") + " · " + report.total;
        element("inspectionTitle").textContent = title;
        element("inspectionNote").textContent = label("orphanNote") + (data.review ? " " + label("deleted") : "");
        showRows("inspectionRows", Object.entries(report.tables));
        if (!button.hidden) button.onclick = () => {
            dialog.close();
            decide(title, label("orphanNote"), label("clean"),
                () => loadPage(currentPage, {action:"clean", digest:report.digest}));
        };
    } else {
        element("inspectionTitle").textContent = label("diskCheck");
        element("inspectionNote").textContent = data.disks.length ? label("diskNote") : label("empty");
        showRows("inspectionRows", data.disks.map(d => [d.root + " · " + (d.mount || "—"), label(d.state) + " · " + d.count]));
    }
    dialog.showModal();
}

function showDiff(data) {
    const body = element("diff");
    body.replaceChildren();
    for (const item of data.diff) {
        const section = document.createElement("section");
        const heading = document.createElement("strong");
        heading.textContent = item.name + " · " + item.kind;
        const id = document.createElement("p");
        id.textContent = item.id;
        section.append(heading, id);
        if (item.removed) {
            const deleted = document.createElement("del");
            deleted.textContent = label("deleted");
            section.append(deleted);
        }
        for (const [key, values] of Object.entries(item.fields)) {
            const field = document.createElement("strong");
            field.textContent = label(key);
            section.append(field);
            for (const [index, tag] of ["del", "ins"].entries()) {
                const line = document.createElement(tag);
                line.textContent = (index ? "+ " : "− ") + (values[index] ?? "—");
                section.append(line);
            }
        }
        body.append(section);
    }
    element("diffRange").textContent = (data.start + 1) + "–" + (data.start + data.diff.length) + " / " + data.size;
    element("earlier").disabled = !data.start;
    element("later").disabled = data.start + data.diff.length >= data.size;
    element("earlier").onclick = () => loadPage(currentPage, {action: "compare", start: data.start - 25});
    element("later").onclick = () => loadPage(currentPage, {action: "compare", start: data.start + 25});
    if (!element("comparison").open) element("comparison").showModal();
    element("comparison").scrollTop = 0;
}

function renderPage(data) {
    if (data.error) return resetLibrary(data.error, data.detail);
    if (data.repairReport || data.repairReview || data.disks || data.orphans || data.extended || data.rejected || data.selection || data.preview || data.diff || data.uploadPlan || data.sqlResult) {
        busy(false);
        updateTools();
        element("back").disabled = !lastPage.offset;
        element("more").disabled = lastPage.offset + lastPage.cards.length >= lastPage.groups;
        element("prev").disabled = !currentPage;
        element("next").disabled = (currentPage + 1) * lastPage.limit >= lastPage.total;
        if (data.extended) return;
        if (data.repairReport) return repairUI.scan(data.repairReport, data.pending);
        if (data.repairReview) return repairUI.review(data.repairReview.repair, data.repairReview.remaining);
        if (data.disks || data.orphans) return inspectResults(data);
        if (data.sqlResult) {
            showSQL(data.sqlResult);
        } else if (data.uploadPlan) {
            if (element("upload").disabled) return;
            const plan = data.uploadPlan;
            const removed = plan.changes.filter(change => change.remove).length;
            const forced = plan.repair?.mode === "purge";
            const counts = plan.repair ? repairUI.title() + " " + plan.repair.total :
                plan.cleanup ? label("orphans") + " " + plan.cleanup.total :
                label("editedCount") + " " + (plan.changes.length - removed) +
                " · " + label("deletedCount") + " " + removed;
            servicePrompt = true;
            decide(label("upload") + " · " + counts, label("uploadInfo") + (forced ? " " + repairUI.backup() : ""), label("upload"), () => {
                plan.keepBackup = forced || element("keepBackup").checked;
                uploadChanges(plan);
            }, !forced);
        } else if (data.rejected) {
            if (data.rejected === "stale") markStale();
            element(element("record").open ? "editError" : "warning").textContent =
                [label(data.rejected), data.state && label(data.state), data.reason].filter(Boolean).join(" · ");
        } else if (data.selection) {
            selected = new Set(data.selection);
            element("results").textContent = lastPage.total
                ? (currentPage * lastPage.limit + 1) + "–" + (currentPage * lastPage.limit + lastPage.rows.length) + " / " + lastPage.total
                : label("empty");
            if (data.skipped) element("warning").textContent = label("skipped") + " · " + data.skipped;
            else if (!selected.size) element("warning").textContent = label("noProblems");
            updateTools();
        } else if (data.preview) {
            decide(label("removeOne") + " (" + data.preview + ")?",
                data.examples.join(" · ") + "\n" + label("extra") + " " + data.extra + "\n" + label("filesSafe"),
                label("removeOne"), () => loadPage(currentPage, {action: "delete", count: data.preview}));
        } else showDiff(data);
        return;
    }
    if (data.progress) {
        element("results").textContent = label("scanning") + " " + data.progress + " / " + data.total;
        return;
    }
    if (data.detail) {
        showForm(data.detail);
        const poster = element("poster");
        poster.hidden = !data.poster;
        if (data.poster) poster.src = "data:image/jpeg;base64," + data.poster;
        else poster.removeAttribute("src");
        element("record").showModal();
        data = lastPage;
    } else {
        if (element("record").open) element("record").close();
        if (lastPage && lastPage.undo !== data.undo) selected.clear();
        filters.group = data.group;
    }
    if (data.repairPending && !lastPage?.repairPending)
        repairUI.review(data.repairPending.repair, data.repairPending.remaining);
    lastPage = data;
    if (element("browser").hidden) {
        customCopy = data.custom || "";
        copySource = data.source;
        element("notice").textContent = (customCopy ? label("customCopy") + " · " + customCopy : label("snapshot")) +
            " · " + new Date().toLocaleString() + " · " + label("hint");
        element("sessionBar").hidden = false;
        clockTimer = setInterval(tick, 1000);
        element("tools").hidden = false;
        element("browser").hidden = false;
    }
    element("collection").replaceChildren(new Option(label("collections"), ""),
        ...Object.entries(data.libraries).map(([id, name]) => new Option(name, id)));
    element("collection").value = filters.lib;
    element("problems").textContent = label(data.scanned ? "issues" : "problems");
    element("problems").setAttribute("aria-pressed", String(filters.problems));
    element("issueFilter").hidden = !filters.problems;
    element("issue").replaceChildren(new Option(label("all"), ""),
        ...["missing","offline","detached","unmounted","rootDown","emptyRoot","denied","unknown","dupPath","dupEpisode","dupTitle"]
            .map(key => new Option(label(key), key)));
    element("issue").value = filters.issue || "";
    element("scan").hidden = !data.scanned;
    element("selection").textContent = data.groupName || label(filters.problems ? "issues" : "everything");
    const counts = data.counts;
    const types = Object.keys(counts);
    if (filters.type && !types.includes(filters.type)) types.push(filters.type);
    element("media").replaceChildren(new Option(label("all"), ""),
        ...types.sort().map(t => new Option(t + " (" + (counts[t] || 0) + ")", t)));
    element("media").value = filters.type;
    currentPage = data.page;
    const start = currentPage * data.limit;
    const end = start + data.rows.length;
    element("items").replaceChildren(...data.rows.map(showItem));
    element("results").textContent = data.total ? (start + 1) + "–" + end + " / " + data.total : label("empty");
    busy(false);
    updateTools();
    showCards(data);
    element("prev").disabled = !currentPage;
    element("next").disabled = end >= data.total;
}

async function copyLiveDatabase(proc, data) {
    if (!admin || !loginAccount) return resetLibrary("walAccess");
    if (snapshotJob) return resetLibrary("copyFailed");
    try {
        snapshotJob = cockpit.spawn(
            ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/admin.py",
             "sessionCopy", loginAccount, data.snapshot, data.source],
            {superuser: "require", err: "message"});
        const result = JSON.parse(await snapshotJob);
        if (channel === proc && !result.ok) resetLibrary("copyFailed");
    } catch (error) {
        if (channel === proc) resetLibrary("copyFailed");
    } finally {
        if (channel === proc) snapshotJob = null;
    }
}

function openLibrary() {
    if (channel || updating) return;
    filters = {query: "", type: "", group: "", lib: "", problems: false, offset: 0};
    element("open").hidden = true;
    element("release").hidden = false;
    element("notice").setAttribute("role", "status");
    element("notice").textContent = label("copying");
    let buffer = "";
    try {
        const proc = cockpit.spawn(
            ["/usr/bin/python3", "-I", "-B", "/usr/lib/cockpit-jellyfin-db-editor/library.py"],
            {superuser: false, err: "message"}
        );
        channel = proc;
        renderUpdate();
        proc.stream(chunk => {
            if (channel !== proc) return;
            buffer += chunk;
            const lines = buffer.split("\n");
            buffer = lines.pop();
            try {
                for (const line of lines) if (line && channel === proc) {
                    const data = JSON.parse(line);
                    if (data.snapshot) {
                        copyLiveDatabase(proc, data);
                        continue;
                    }
                    if (!data.progress) {
                        deadline = Date.now() + (data.minutes || prefs.minutes) * 60000;
                        tick();
                    }
                    renderPage(data);
                }
            } catch (error) {
                resetLibrary("disconnected");
            }
        });
        const ended = error => {
            if (channel === proc) {
                channel = null;
                resetLibrary("disconnected");
            }
        };
        proc.then(() => ended(), ended);
    } catch (error) {
        resetLibrary("disconnected");
    }
}

function loadPage(page, options = {}) {
    if (!channel || element("browser").getAttribute("aria-busy") === "true") return;
    element("warning").textContent = "";
    busy(true);
    try {
        if (options.scan) element("results").textContent = label("scanning");
        const {limit, thumbnails, minutes} = prefs;
        channel.input(JSON.stringify({...filters, page, limit, thumbnails, minutes, ...options}) + "\n", true);
    } catch (error) {
        resetLibrary("disconnected");
    }
}

element("open").onclick = openLibrary;
element("release").onclick = () => {
    if (lastPage?.dirty) decide(label("discard"), label("discardInfo"), label("release"), () => resetLibrary());
    else resetLibrary();
};
element("filters").onsubmit = event => {
    event.preventDefault();
    selected.clear();
    if (filters.query !== element("query").value) {
        filters.offset = 0;
        filters.group = "";
        filters.whole = false;
    }
    filters.query = element("query").value;
    filters.type = element("media").value;
    loadPage(0);
};
element("media").onchange = () => element("filters").requestSubmit();
element("issue").onchange = () => {
    filters.issue = element("issue").value;
    changeView(true);
};
function changeView(problems, scan = false) {
    if (!problems) filters.issue = "";
    selected.clear();
    filters.lib = element("collection").value;
    filters.whole = false;
    filters.group = filters.type = filters.query = element("query").value = "";
    filters.offset = 0;
    filters.problems = problems;
    loadPage(0, {scan});
}
element("collection").onchange = () => changeView(filters.problems);
element("everything").onclick = () => changeView(false);
element("problems").onclick = () => changeView(!filters.problems, !lastPage.scanned);
element("scan").onclick = () => changeView(true, true);
element("back").onclick = () => { filters.offset -= 20; loadPage(currentPage); };
element("more").onclick = () => { filters.offset += 20; loadPage(currentPage); };
element("prev").onclick = () => loadPage(currentPage - 1);
element("next").onclick = () => loadPage(currentPage + 1);
window.addEventListener("pagehide", () => resetLibrary());
