# Jellyfin DB Editor dla Cockpita 1.0.3

[English instructions](README.en.md)

Przed pierwszą zmianą utwórz ręczny backup
i pobierz go poza serwer. Pakiet wymaga Cockpita, Pythona 3.10 lub nowszego
i systemd. Pillow zapewnia miniaturki. Wtyczka korzysta z lokalnej usługi
`jellyfin.service`. Nie obsługuje kontenerów ani zdalnych serwerów Jellyfina.

## Aktualizacje wtyczki

Lokalne kompilacje mają czwarty człon, np. `1.0.2.23`. Można je instalować
ręcznie. Opcja `--force` wymaga zgodności wszystkich czterech liczb.
Aktualizator pomija publiczne `1.0.2`, a nowsze wydanie `1.0.3` zaoferuje normalnie.
Z GitHuba pobiera wyłącznie stabilne wydania trzyczłonowe.

Wersję 1.0.0 zaktualizuj jednorazowo instalatorem. Od wersji 1.0.1 panel
**Aktualizacje** sprawdza stabilne wydania na GitHubie co 24 godziny przy
otwartej stronie lub po powrocie. Każde konto może wyłączyć tę funkcję lub
sprawdzić wydania ręcznie. Serwer nie wysyła do GitHuba danych z bazy.

Zamknij kopię roboczą i włącz dostęp administracyjny w Cockpicie. Potwierdź
wersję i poczekaj na przycisk **Wczytaj wtyczkę ponownie**. Serwer weryfikuje
SHA-256 instalatora oraz pakietu DEB, RPM lub Arch i aktualizuje pakiet pod
tą samą blokadą, której używają backup i przywracanie. Jellyfin działa dalej.
Pozostali administratorzy powinni zakończyć pracę przed odświeżeniem panelu.
Jeśli brakuje zależności, użyj zwykłego instalatora i sprawdź komunikaty.

## Instalator uniwersalny

Zakończ edycję i poczekaj na zakończenie operacji serwera. Pobierz z
[wydania 1.0.3](https://github.com/falezor/cockpit-jellyfin-db-editor/releases/tag/v1.0.3)
plik `Cockpit-Jellyfin-CLI-Installer-1.0.3.sh`. Wykonaj w katalogu pobierania

```sh
bash Cockpit-Jellyfin-CLI-Installer-1.0.3.sh
```

Na pulpicie Linux x86-64 można też nadać plikowi
`Cockpit-Jellyfin-GUI-Installer-1.0.3-x86_64.AppImage` prawo wykonywania
i uruchomić go dwuklikiem. W razie problemu z FUSE uruchom go z opcją
`--appimage-extract-and-run`. Oba pliki zawierają te same paczki.

Uruchom instalator bez sudo. Skrypt CLI domyślnie pokazuje menu terminalowe
również na pulpicie i w WSLg. AppImage najpierw próbuje otworzyć okno GTK 3
przez PyGObject. Jeśli grafika jest niedostępna, przechodzi do menu
terminalowego (whiptail lub lista numerowana). Opcje `--gui` i `--menu`
wymuszają konkretny widok.
Wyniki kontroli pozostają w oknie. W menu terminalowym Enter pozwala wrócić
do wyboru akcji. Instalacja, aktualizacja i usuwanie wymagają terminala
do potwierdzenia sudo i operacji menedżera pakietów.

Jeden plik zawiera wszystkie paczki. Skrypt wybiera lokalną paczkę i sprawdza
SHA-256 bez połączenia z GitHubem. Menedżer pakietów może pobrać zależności.
Zawsze pobieraj instalator z docelowego wydania. Możesz pominąć menu.
Opcje `--check` i `--verify` sprawdzają system i paczkę. Do `--install`,
`--update` oraz `--uninstall` użyj sudo. Aktualizacja wymaga zainstalowanej wtyczki.

Aby wgrać inną kompilację tej samej wersji, wybierz **Zainstaluj ponownie tę samą wersję**
w GUI lub menu terminala. W CLI użyj `sudo bash ./Cockpit-Jellyfin-CLI-Installer-1.0.3.sh --force`
(podstaw nazwę swojego pliku). Działa również `--update --force`. Instalator wymaga
zgodnej wersji, weryfikuje sumę SHA-256 i zachowuje blokadę obniżenia wersji.

Pobierz też `SHA256SUMS` do tego samego katalogu. Polecenie
`sha256sum --check --ignore-missing SHA256SUMS` powinno potwierdzić
zgodność wybranego instalatora. Pakiet RPM nie jest podpisany. openSUSE
może poprosić o dodatkowe potwierdzenie. Sprawdź źródło pliku.

Skrypt rozpoznaje wybrane systemy z APT, DNF, Zypper i Pacman.
RPM i Arch są eksperymentalne. Weryfikacja formatu paczki nie potwierdza
działania na konkretnej dystrybucji. Po instalacji sprawdź diagnostykę.
Pełny edytor sprawdzono na serwerze Ubuntu. Testy instalacji, aktualizacji
i usuwania RC3 na Debianie 13, Fedorze 44, openSUSE Tumbleweed i Arch Linux
wykorzystywały kontenery z Cockpit Bridge i symulowaną usługą Jellyfina.

Pakiet jest przeznaczony dla lokalnej usługi Jellyfina zarządzanej przez systemd.
Przy samodzielnym budowaniu na Debianie lub Ubuntu możesz użyć lokalnej paczki

```sh
sudo apt install ./cockpit-jellyfin-db-editor_1.0.3_all.deb
```

Po aktualizacji odśwież stronę Cockpita. Przed przeładowaniem zakończ pracę
na otwartej kopii, ponieważ zamknięcie sesji usuwa niewysłane zmiany.

## Sesje, zapis i odzyskiwanie

Zwykłe konto potrzebuje odczytu bazy do pracy na prywatnej kopii. Domyślny
czas bezczynności wynosi 30 minut. Ustawienia są w
`~/.config/cockpit-jellyfin-db-editor/settings.json`. Do obsługi usługi,
historii, backupów i zapisu włącz dostęp administracyjny w Cockpicie.
Kopia z niestandardowej ścieżki nie umożliwia wysłania zmian na serwer.

Upload i przywracanie mogą przerwać odtwarzanie. Jeśli Jellyfin działał,
wtyczka zatrzyma usługę i spróbuje ją ponownie uruchomić. W razie błędu
po podmianie spróbuje przywrócić oryginalne pliki. To zabezpieczenie
działa również po odznaczeniu domyślnej opcji backupu przy wysyłaniu.
Przywracanie nie tworzy trwałej kopii obecnej bazy.

Wtyczka automatycznie tworzy prywatny katalog roboczy na tym samym punkcie
montowania co baza. Jeśli cały dostępny katalog należy do usługi Jellyfin,
wtyczka tworzy obok bazy katalog dostępny tylko dla roota i przygotowuje
tymczasową kopię SQLite w chronionym katalogu backupów. Potrzebuje wtedy
wolnego miejsca w obu lokalizacjach, również przy wyłączonym backupie.
Uprawnienia katalogu danych Jellyfina pozostają bez zmian.

Po zerwaniu połączenia odśwież status i sprawdź historię operacji przed
ponowieniem. Zadanie uruchomione przez systemd może wciąż trwać.
Jeżeli odzyskiwanie się nie powiodło, wstrzymaj kolejne zapisy. Sprawdź
`systemctl status jellyfin` i `journalctl -u jellyfin`, zachowaj wskazany
katalog `.jf-restore-*` oraz pliki bazy i skorzystaj ze zweryfikowanej kopii.
Automatyczne odzyskiwanie nie gwarantuje ochrony przy utracie zasilania.

Backupy i historia znajdują się w `/var/backups/cockpit-jellyfin-db-editor/`.
Historia jest odczytywana na żądanie po 50 wpisów. Baza historii ma limit
100 MiB i usuwa najstarsze wpisy partiami. Nazwa konta pochodzi z interfejsu
Cockpita i służy wyłącznie do identyfikacji operacji.

Wybierz Odinstaluj w instalatorze lub wykonaj
`sudo bash Cockpit-Jellyfin-CLI-Installer-1.0.3.sh --uninstall`.
Usunięcie pakietu pozostawia dane Jellyfina, backupy, historię i ustawienia.

W trybie administratora odświeżanie statusu sprawdza też, czy inna sesja
podmieniła plik bazy. Wtedy Upload zostaje zablokowany, a zmiany można
nadal porównać i cofnąć. Przy wyłączonym odświeżaniu kontrola działa przy
próbie wysłania zmian. Zmiany rekordów w tym samym pliku podlegają osobnej
kontroli konfliktów podczas wysyłania.

Wtyczka sprawdza listę backupów przy odświeżaniu tylko wtedy, gdy jest otwarta.
Przed usunięciem lub przywróceniem backupu ponownie weryfikuje listę pod
blokadą, a przy przywracaniu również tożsamość docelowego pliku bazy.
Po ostrzeżeniu otwórz listę ponownie i sprawdź wybór.
Każda kopia przechowuje wynik ostatniego filtra i do 80 miniaturek.
Ponowne skanowanie odświeża te dane.

### Naprawa bazy

Otwórz kopię roboczą i wybierz **Naprawa bazy**. Przycisk **?** obok wyświetla opis.
Skan pokazuje naruszenia kluczy obcych, stan systemowego rekordu `PLACEHOLDER` i liczbę osieroconych wpisów `UserData`.
Domyślnie zaznaczone są dostępne opcje przywrócenia brakującego rekordu oraz usunięcia osieroconej historii.
**Usunięcie kasuje postęp i status obejrzenia tych wpisów.** Przy wysyłaniu takiej naprawy backup jest obowiązkowy.

Zamiast usuwania możesz eksperymentalnie odzyskać historię jednoznacznie dopasowanych odcinków.
Dopasowanie wymaga zgodności IMDb, TVDB, sezonu i odcinka. Konflikty i duplikaty są pomijane.
Naprawa nie przywraca filmów ani odcinków. Sprawdź podsumowanie i zatwierdź zmiany na kopii.
Wyślij je osobno przez **Upload**. Pozostałe naruszenia wymagają osobnej analizy.

## Wymiana kopii z edytorem desktopowym

Wybierz **Eksportuj .jfbackup** obok wybranej kopii. W edytorze otwórz
**Historia → Importuj backup** i wskaż pobrany plik. W drugą stronę
użyj **Eksportuj .jfbackup** w historii edytora. Plik znajdziesz w folderze
backupów edytora. W Cockpicie wybierz **Importuj backup**.

Format zawiera jedną pełną bazę SQLite. Suma SHA-256 pozwala wykryć uszkodzenia.
Plik jest niezaszyfrowany i nie potwierdza tożsamości nadawcy. Importuj
wyłącznie zaufane kopie. Import nie zmienia ścieżek do mediów.

## Backupy

Włącz dostęp administracyjny w Cockpicie i rozwiń listę backupów. Lista pokazuje
łączny rozmiar i liczbę kopii. Operacje dotyczą serwera i są wspólne dla kont.

- **Pobierz .db** przekazuje do przeglądarki pojedynczy plik SQLite. Baza zawiera
  dane prywatne, m.in. konta i historię oglądania. Chroń pobrany plik.
- **Importuj backup** przyjmuje zaufaną, samodzielną bazę SQLite Jellyfina.
  Możesz użyć pliku pobranego z tej listy. Nie kopiuj samego pliku aktywnej
  bazy, ponieważ część danych może nadal być w WAL. Import pomija nazwę
  źródłową i tworzy nową pozycję dopiero po weryfikacji integralności.
  Zrzuty SQL i archiwa ZIP nie są obsługiwane.
- Porównaj zaimportowaną kopię z aktualną bazą. Przywracanie to osobna
  operacja wymagająca zgodnego schematu. Jeśli chcesz zachować stan sprzed
  przywracania, najpierw utwórz ręczny backup.

Domyślnie serwer zachowuje 10 najnowszych automatycznych kopii bezpieczeństwa.
Wartość 0 wyłącza ich automatyczne usuwanie. **Zapisz limit** pokazuje
liczbę i rozmiar kopii do usunięcia. Po potwierdzeniu starsze kopie są trwale
usuwane. Limit działa też po udanym wysłaniu zmian z włączonym backupem.
Obejmuje typy `upload` i `safety`. Kopie ręczne, importowane i starsze bez
oznaczenia pozostają na dysku. Zmiana listy przez drugiego administratora
wymaga odświeżenia listy i ponownego potwierdzenia.

## Sprawdzanie bibliotek

1. Utwórz kopię roboczą i wybierz **Sprawdź foldery bibliotek**.
   Sprawdź ścieżki, punkty montowania i liczby rekordów.
2. Włącz widok problemów i wybierz rodzaj problemu. Pojedynczy brakujący
   plik w dostępnej bibliotece i niedostępna biblioteka mają różne statusy.
3. Przejrzyj zaznaczenie przed usunięciem. Duplikaty wymagają oceny użytkownika.
   Usunięcie serii może objąć również jej sezony i odcinki.
4. Jeśli urządzenie zostało ponownie zamontowane, otwórz nową kopię po
   rozliczeniu dotychczasowych zmian. Zmiana montowania w trakcie sesji
   blokuje usuwanie z tego urządzenia.

Wtyczka korzysta z widoku montowań bieżącego procesu, /etc/fstab oraz lsblk.
Zapamiętuje poznane punkty montowania bibliotek w pliku
`~/.config/cockpit-jellyfin-db-editor/mounts.json` danego konta.
Przy pierwszym uruchomieniu może nie rozpoznać wcześniej odłączonego dysku
spoza fstab, jeśli pod jego ścieżką pozostał niepusty katalog.
Usuwanie zmienia rekordy bazy, pliki multimedialne pozostają na dysku.

## Osierocone powiązania

Skan wykrywa odwołania do nieistniejących BaseItems.Id w tabelach z kluczem
obcym oraz kolumnach ItemId i BaseItemId tabel BaseItem* bez takiego klucza.
Pomija UserData, BaseItems, puste wartości i zerowe GUID-y. Liczy wiersze,
więc dwa brakujące odwołania w jednym wierszu dają jeden wynik.

Zacznij od kopii bez oczekujących zmian. Przejrzyj liczby według tabel,
wybierz **Wyczyść w kopii roboczej** i potwierdź. Możesz użyć porównania
lub cofnięcia. Dopiero wysłanie zmian z uprawnieniami administratora
uruchamia podmianę bazy. Przed pierwszym testem pozostaw włączony backup.
Jeśli zestaw osieroconych wierszy się zmieni, operacja zostanie przerwana.

## Weryfikacja aktualizacji

Aktualizacja z panelu wymaga python3-cryptography, podpisu Ed25519 instalatora CLI
(plik `.sh.sig`) i zgodności SHA-256. Brak przypisanego klucza publicznego blokuje
aktualizację. Ręczna instalacja skryptu nie weryfikuje jego własnego podpisu.
Limit importu kopii to 32 GiB.

### Zabezpieczenia w 1.0.3

Instalator i operacje administracyjne korzystają z tej samej blokady od pierwszej instalacji.
Przy imporcie kopii walidator SQLite działa bez roota i potrzebuje miejsca na dodatkową kopię
w `/var/tmp` oraz 64 MiB zapasu. Limit czasu to 5 minut. Pliki źródłowe pozostają bez zmian.
Diagnostyka techniczna dla administratora jest dostępna przez
`sudo journalctl -t cockpit-jellyfin-db-editor` lub w lokalnym dzienniku authpriv.

Jeśli SQLite wymaga dostępu do WAL, włącz dostęp administracyjny i ponów próbę. Konto usługi tworzy kopię bez zatrzymywania Jellyfina. Edycja działa na koncie logowania. Własne ścieżki nie korzystają z pomocnika.
