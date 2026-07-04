#define MyAppName "PétrelDetect"
#define MyAppVersion "1.0"
#define MyAppPublisher "Conservation des Pétrels"
#define MyAppExeName "PetrelDetect.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PetrelDetect
DefaultGroupName={#MyAppName}
AllowNoIcons=no
OutputDir=..\dist\installer
OutputBaseFilename=PetrelDetect_Setup
SetupIconFile=..\src\assets\petrel_detect.ico
WizardImageFile=..\installer\wizard_banner.bmp
WizardSmallImageFile=..\installer\wizard_icon.bmp
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"; Flags: checked

[Files]
Source: "..\dist\PetrelDetect\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Messages]
WelcomeLabel1=Bienvenue dans l'assistant d'installation de [name]
WelcomeLabel2=Cet assistant va installer [name/ver] sur votre ordinateur.%n%nCet outil permet de détecter automatiquement les pétrels et les rats sur vos photos de pièges photographiques.%n%nCliquez sur Suivant pour continuer.
FinishedHeadingLabel=Installation de [name] terminée
FinishedLabel=L'installation de [name] est terminée.%n%nCliquez sur Terminer pour quitter l'assistant. L'application va démarrer automatiquement.
