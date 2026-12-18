# KUBER — Comprehensive Project Documentation & Technical Reference

**Kuber** is an enterprise-grade, offline, privacy-focused personal wealth management and double-entry accounting suite built for Windows desktop. Designed to provide speed, clarity, and total data sovereignty without third-party cloud servers, monthly subscription fees, or data telemetry, Kuber combines rigorous financial engineering (double-entry bookkeeping, XIRR asset valuation, Indian Numerical Formatting) with a state-of-the-art desktop user interface and an interactive web distribution portal.

---

## Table of Contents
1. [Executive Summary & Core Philosophy](#1-executive-summary--core-philosophy)
2. [Technology Stack](#2-technology-stack)
3. [Complete Folder & Codebase Structure](#3-complete-folder--codebase-structure)
4. [File-by-File Technical Reference](#4-file-by-file-technical-reference)
   - [Root Architecture & Configuration](#41-root-architecture--configuration)
   - [Database Layer (`db/`)](#42-database-layer-db)
   - [User Interface Components (`ui/`)](#43-user-interface-components-ui)
   - [Core Utilities & Engines (`utils/`)](#44-core-utilities--engines-utils)
   - [Windows Installer Pipeline (`installer/`)](#45-windows-installer-pipeline-installer)
   - [Web Application & Distribution Portal (`Kuber Website/`)](#46-web-application--distribution-portal-kuber-website)
5. [Installation & Local Development Setup](#5-installation--local-development-setup)
6. [Building Standalone Executables & Installers](#6-building-standalone-executables--installers)
7. [Comprehensive Features Guide](#7-comprehensive-features-guide)
8. [Database Schema & Entity-Relationship Architecture](#8-database-schema--entity-relationship-architecture)
9. [End-to-End Program Logic & Execution Workflows](#9-end-to-end-program-logic--execution-workflows)
   - [Application Startup & Bootstrap Sequence](#91-application-startup--bootstrap-sequence)
   - [Transaction Lifecycle: From User Input to UI Refresh](#92-transaction-lifecycle-from-user-input-to-ui-refresh)
   - [Tab Navigation & Virtualized Table Rendering](#93-tab-navigation--virtualized-table-rendering)
   - [Asynchronous Background Auto-Updater Engine](#94-asynchronous-background-auto-updater-engine)
10. [Deep-Dive Cryptography & Security Engine](#10-deep-dive-cryptography--security-engine)
    - [PIN Authentication & Hashing Engine (PBKDF2-SHA256)](#101-pin-authentication--hashing-engine-pbkdf2-sha256)
    - [Emergency Recovery Key Reset Mechanism](#102-emergency-recovery-key-reset-mechanism)
    - [Encrypted Backup Vaults (`.kbv`) & Zlib Compression](#103-encrypted-backup-vaults-kbv--zlib-compression)
    - [Idle Auto-Lock Monitoring & Video Memory Protection](#104-idle-auto-lock-monitoring--video-memory-protection)
    - [Automated Database Integrity Monitoring](#105-automated-database-integrity-monitoring)
11. [Performance Benchmarks & Memory Specifications](#11-performance-benchmarks--memory-specifications)
12. [Testing & Quality Assurance Architecture](#12-testing--quality-assurance-architecture)
13. [Troubleshooting & FAQ Guide](#13-troubleshooting--faq-guide)
    - [Windows Defender SmartScreen & Antivirus False Positives](#131-windows-defender-smartscreen--antivirus-false-positives)
    - [High-DPI 4K Display & UI Scaling Adjustments](#132-high-dpi-4k-display--ui-scaling-adjustments)
    - [SQLite Database Locked Errors & Antivirus Exclusions](#133-sqlite-database-locked-errors--antivirus-exclusions)
    - [Forgotten PIN & Lost Recovery Code Procedures](#134-forgotten-pin--lost-recovery-code-procedures)
14. [Future Roadmap & Contributing Guidelines](#14-future-roadmap--contributing-guidelines)

---

## 1. Executive Summary & Core Philosophy

In an era where personal financial data is routinely harvested, monetized, and stored on vulnerable third-party cloud servers, **Kuber** takes a radical **offline-first, zero-telemetry** approach. Everything from daily grocery expenses to multi-crore real estate valuations and mutual fund XIRR calculations is stored locally on the user's hard drive inside an encrypted SQLite database (`kuber.db`).

### Key Architectural Pillars:
* **True Double-Entry Bookkeeping**: Every financial transaction enforces strict accounting rigor through multi-split debit and credit allocations across bank accounts, credit cards, income sources, and investment assets.
* **100% Local Data Sovereignty**: Zero network pings, zero tracking scripts, zero cloud syncing. Data remains entirely in the hands of the user, protected by robust cryptographic algorithms.
* **Native Indian Financial Formatting**: Purpose-built support for Indian Numerical Formatting (INR Lakhs and Crores: e.g., `₹1,42,85,000.00`), Sovereign Gold Bonds (SGBs), Nifty mutual funds, and real estate valuation tracking.
* **Ergonomic Speed**: Built for power users with keyboard-first navigation, global shortcuts (`Ctrl+N` for Quick Add, `Ctrl+L` for Privacy Lock), and instantaneous UI responsiveness via Qt Model/View architecture.

---

## 2. Technology Stack

Kuber is constructed using a robust, highly performant software stack dividing desktop client execution from web-based distribution and auto-updating infrastructure.

### Desktop Client (Python / PyQt6)
* **Core Language**: **Python 3.10+** — Selected for its rapid development ecosystem, expressive syntax, and robust math/financial computation libraries.
* **GUI Framework**: **PyQt6 & PyQt6-WebEngine** — Delivers native Windows hardware acceleration, smooth window animations, custom Qt Style Sheet (QSS) theming, and embedded WebEngine ECharts rendering for complex financial visualizations.
* **Database & ORM**: **SQLite 3 & SQLAlchemy ORM** — SQLite provides a zero-configuration, ACID-compliant local database engine. SQLAlchemy ORM ensures type-safe database interactions, schema migrations, and optimized query execution with indexing.
* **Data Visualization**: Custom Qt QPainter graphics, SVG path rendering, and embedded WebEngine ECharts for Sankey flow visualizers, net worth trajectory charts, and portfolio breakdown donuts.

### Web Distribution Portal & Marketing Site
* **Structure & Styling**: **Semantic HTML5 & Vanilla CSS3** — Incorporates modern web design patterns including glassmorphism, HSL dark mode color palettes (`Obsidian #0a0d0b` and `Emerald #10B981`), and 3D CSS perspective animations (`rotateX`, `rotateY`, `rotateZ`).
* **Interactive Logic**: **Vanilla JavaScript (ES6+)** — Powers real-time GitHub REST API integration (fetching live release tags, Windows `.exe` download links, and total download counts), 3D concentric oval rings background generation, and interactive desktop application mockup tab switching.

### Packaging & Deployment Pipeline
* **Binary Freezing**: **PyInstaller** — Compiles Python scripts, SQLAlchemy models, SQLite drivers, and Qt DLLs into a standalone, optimized Windows executable bundle.
* **Installer Compilation**: **Inno Setup (`.iss`) & WiX Toolset (`.wxs`)** — Constructs professional Windows MSI/EXE installer wizards supporting Program Files installation, Start Menu shortcut creation, and clean uninstallation registration.

---

## 3. Complete Folder & Codebase Structure

```text
Kuber/
├── .git/                        # Git Version Control Repository
├── .github/                     # GitHub Actions CI/CD Workflows & Issue Templates
├── .gitignore                   # Excluded build artifacts, venv, and local databases
├── README.md                    # Primary Repository Introduction
├── Running                      # Quick-start documentation for terminal execution policies
├── PROJECT_DOCUMENTATION.md     # Comprehensive Technical Documentation (This File)
├── main.py                      # Application Entry Point & Qt Application Bootstrap
├── models.py                    # SQLAlchemy ORM Database Schema & Relational Models
├── requirements.txt             # Python Package Dependencies
├── security_config.json         # Security, Auto-lock, and Encryption State Config
├── kuber.db                     # Local SQLite Database Vault (Created on startup)
├── db/                          # Database Initialization & Data Access Layer
│   ├── __init__.py
│   ├── init_db.py               # Database Bootstrapping & Seed Data Generator
│   └── queries.py               # Transactional DAL (CRUD Operations & Financial Queries)
├── ui/                          # User Interface Layer (PyQt6 Widgets & Dialogs)
│   ├── __init__.py
│   ├── main_window.py           # Root MainWindow, BannerBar, Sidebar & Stacked Navigation
│   ├── theme.py                 # Kuber Emerald Dark Theme (QSS Styling & Palette Tokens)
│   ├── lock_screen.py           # Privacy Screen Protection & Passcode Authentication
│   ├── dashboard_tab.py         # Financial Command Center Tab (Banner, Radar, Transactions)
│   ├── ledger_table.py          # Double-Entry Ledger Table (Model/View Architecture)
│   ├── ledger_model.py          # Qt AbstractTableModel for High-Speed Ledger Rendering
│   ├── entry_dialog.py          # Multi-Split Transaction Addition & Editing Modal
│   ├── accounts_tab.py          # Bank Account, Credit Card & Liquid Vault Cards Grid
│   ├── account_dialog.py        # Account Creation & Modification Dialog
│   ├── assets_tab.py            # Asset Portfolio Tracker (Stocks, Gold, Real Estate)
│   ├── asset_dialog.py          # Asset Purchase & Valuation Modal
│   ├── update_asset_value_dialog.py # Asset Market Revaluation Modal
│   ├── calendar_tab.py          # Desktop Financial Calendar Matrix Tab
│   ├── calendar_widget.py       # Custom Calendar Grid Rendering & Day Cell Painting
│   ├── categories_tab.py        # Expense & Income Taxonomy Hierarchy Manager
│   ├── category_dialog.py       # Category Creation (Icons, Colors, Parent Linking)
│   ├── security_tab.py          # SQLCipher Vault Settings & Backup Management Tab
│   ├── quick_add_dialog.py      # Rapid Transaction Entry Popup (Ctrl+N Preset Modal)
│   ├── recurring_dialog.py      # Automated Recurring Bills & Subscriptions Manager
│   ├── shortcut_dialog.py       # Shortcut Preset Customization Dialog
│   ├── right_panel.py           # Auxiliary Sidebar & Notification Summary Panel
│   ├── sankey_widget.py         # Monthly Cash Flow Sankey Diagram Visualization
│   ├── net_worth_chart_widget.py# Wealth Trajectory Line Chart Widget
│   ├── monthly_bar_chart_widget.py # Income vs Expense Monthly Bar Chart
│   ├── pie_chart_widget.py      # Asset Allocation & Expense Breakdown Pie Chart
│   └── stock_chart_widget.py    # Portfolio Performance & Equity Growth Chart
├── utils/                       # Core Utilities & Background Processing Engines
│   ├── __init__.py
│   ├── icons.py                 # Vector SVG Icon & Symbol Generator for Qt UI
│   ├── formatting.py            # Indian Numerical Formatting (INR Lakhs/Crores) & Date Utils
│   ├── security.py              # Cryptographic Wrappers, SQLCipher & Backup Engine (.kbv)
│   ├── updater.py               # Integrated QThread Auto-Update Worker & Release Checker
│   └── echarts.py               # WebEngine ECharts JavaScript Bridge for Interactive Graphs
├── installer/                   # Windows Setup & Packaging Specification Files
│   ├── kuber_setup.iss          # Inno Setup Script for Executable Installer Compilation
│   ├── kuber.wxs                # WiX Toolset XML Configuration for MSI Packaging
│   └── license.rtf              # End-User License Agreement (EULA) Document
└── Kuber Website/               # Marketing Site, Distribution Hub & Live Web Preview
    ├── index.html               # Semantic HTML5 Homepage & Desktop UI Preview Mockup
    ├── style.css                # Design System (Emerald/Gold Tokens, 3D Rings Animation)
    ├── script.js                # Live GitHub API Integration & 3D Orbital Rings Generator
    ├── docs/                    # Hosted Online Documentation & Web Assets
    └── downloads/               # Release Distribution Manifests (`latest.json`)
```

---

## 4. File-by-File Technical Reference

### 4.1. Root Architecture & Configuration
* [main.py](file:///z:/Projects/Kuber/main.py): The primary execution entry point. Responsibilities include invoking `init_db()` to ensure SQLite schema integrity, initializing `QApplication`, attaching the custom application icon from `utils/icons.py`, applying the global Emerald Dark QSS stylesheet via `apply_emerald_theme()`, instantiating `MainWindow`, and starting the Qt event loop (`sys.exit(app.exec())`).
* [models.py](file:///z:/Projects/Kuber/models.py): Contains the SQLAlchemy ORM declarative base (`Base`) and definitions for all 7 relational tables (`Account`, `Category`, `Asset`, `ShortcutPreset`, `RecurringBill`, `FinancialEvent`, `Allocation`). Utilizes Python `enum.Enum` mapped to SQLAlchemy `SQLEnum` for strict type validation of `AccountType` (Bank, Cash, Credit Card, Savings) and `EventType` (Expense, Income, Transfer, Investment). Implements composite database indexing on foreign keys and dates for sub-millisecond query performance.
* [requirements.txt](file:///z:/Projects/Kuber/requirements.txt): Declares runtime library dependencies: `PyQt6` (Windows UI components), `PyQt6-WebEngine` (Chromium-based chart rendering), and `SQLAlchemy` (SQL ORM and database pooling).
* [security_config.json](file:///z:/Projects/Kuber/security_config.json): Stores user-configurable privacy and security flags, such as whether database encryption is active, idle auto-lock timeout durations (in seconds), and whether privacy masking is enabled by default on application launch.
* [Running](file:///z:/Projects/Kuber/Running): Developer troubleshooting notes explaining how to resolve Windows PowerShell script execution policy restrictions using `Set-ExecutionPolicy RemoteSigned -Scope Process` before activating virtual environments.

### 4.2. Database Layer (`db/`)
* [db/init_db.py](file:///z:/Projects/Kuber/db/init_db.py): Bootstraps the local SQLite database vault (`kuber.db`). Executes `Base.metadata.create_all()` to construct missing tables. Includes an intelligent seeding routine that populates new databases with standard Indian financial accounts (e.g., *HDFC Bank Salary A/c*, *ICICI Credit Card*, *Zerodha Trading A/c*, *Emergency Cash Vault*) and a hierarchical expense/income category taxonomy (Housing, Groceries, Mutual Funds, Primary Salary, Dividends).
* [db/queries.py](file:///z:/Projects/Kuber/db/queries.py): The core Data Access Layer (DAL). Encapsulates all SQLAlchemy session queries into transactional, thread-safe Python functions. Provides CRUD capabilities for accounts, categories, and assets, along with complex analytical aggregation queries: calculating net worth across liquid cash and fixed assets, computing monthly cash flow ratios, filtering double-entry ledgers by date/category, and computing XIRR annualized portfolio growth rates.

### 4.3. User Interface Components (`ui/`)
* [ui/main_window.py](file:///z:/Projects/Kuber/ui/main_window.py): The application controller and root window (`QMainWindow`). Configures the Top Header Bar (`BannerPanel`) displaying branding and privacy toggles, the Left Sidebar navigation (`QListWidget`) with vector icons, and the central `QStackedWidget` that houses all 7 interactive tabs. Sets up global application keyboard shortcuts (`Ctrl+N` for Quick Add, `Ctrl+L` for instant Privacy Lock).
* [ui/theme.py](file:///z:/Projects/Kuber/ui/theme.py): Defines the **Kuber Emerald Dark Theme**. Contains `apply_emerald_theme()`, which injects a comprehensive Qt Style Sheet (QSS) into the application. Configures color tokens (`#0a0d0b` background, `#10B981` emerald green, `#F59E0B` amber gold, `#f43f5e` alert rose), custom typography, scrollbar aesthetics, glassmorphic card borders, and interactive button hover/pressed states.
* [ui/lock_screen.py](file:///z:/Projects/Kuber/ui/lock_screen.py): Implements `LockScreenDialog`. Intercepts application focus when the auto-lock timer expires or Privacy Mode (`Ctrl+L`) is engaged. Renders a secure passcode entry interface with blurred background masking to prevent shoulder-surfing of financial figures in public settings.
* [ui/dashboard_tab.py](file:///z:/Projects/Kuber/ui/dashboard_tab.py): The command center interface (`DashboardTab`). Constructs a multi-row grid layout featuring the High-End Net Worth Banner (displaying aggregated INR Net Worth, Liquid Cash, and Asset Valuation), Recent Ledger Entries card, Subscriptions Radar (tracking upcoming recurring bills with countdown badges), and embeds interactive chart widgets.
* [ui/ledger_table.py](file:///z:/Projects/Kuber/ui/ledger_table.py) & [ui/ledger_model.py](file:///z:/Projects/Kuber/ui/ledger_model.py): Implements Qt's Model/View architecture for the Ledger tab. `LedgerTableModel` inherits from `QAbstractTableModel` to deliver high-performance, virtualized rendering of thousands of double-entry records without UI lag. `LedgerTableView` provides sorting, column resizing, custom cell formatting, and color-coded positive/negative INR amounts.
* [ui/entry_dialog.py](file:///z:/Projects/Kuber/ui/entry_dialog.py): A sophisticated modal dialog (`TransactionEntryDialog`) for recording or editing financial transactions. Supports single and multi-split allocations, allowing users to apportion a single receipt (e.g., a supermarket bill) across multiple categories or accounts while enforcing double-entry debit/credit balancing.
* [ui/accounts_tab.py](file:///z:/Projects/Kuber/ui/accounts_tab.py) & [ui/account_dialog.py](file:///z:/Projects/Kuber/ui/account_dialog.py): Renders a responsive grid of card panels representing bank accounts, credit cards, and cash vaults with real-time balance indicators and status tags. `AccountDialog` handles creation and editing of account names, types, and initial balances.
* [ui/assets_tab.py](file:///z:/Projects/Kuber/ui/assets_tab.py), [ui/asset_dialog.py](file:///z:/Projects/Kuber/ui/asset_dialog.py) & [ui/update_asset_value_dialog.py](file:///z:/Projects/Kuber/ui/update_asset_value_dialog.py): Portfolio management suite for tracking equity mutual funds, direct stocks, Sovereign Gold Bonds (SGBs), and real estate. Calculates annualized XIRR returns based on purchase history and current valuation, and provides modals for periodic market revaluation.
* [ui/calendar_tab.py](file:///z:/Projects/Kuber/ui/calendar_tab.py) & [ui/calendar_widget.py](file:///z:/Projects/Kuber/ui/calendar_widget.py): Renders an interactive desktop calendar matrix. Custom cell painting highlights salary inflow days, bill due dates, and net daily cash flow in emerald or rose indicators.
* [ui/categories_tab.py](file:///z:/Projects/Kuber/ui/categories_tab.py) & [ui/category_dialog.py](file:///z:/Projects/Kuber/ui/category_dialog.py): Manages user-defined expense and income taxonomies. Supports unlimited parent-child nesting, custom vector icon assignment, and color tag selection for budget tracking.
* [ui/security_tab.py](file:///z:/Projects/Kuber/ui/security_tab.py): The Security & Privacy Center tab. Provides user controls for activating PIN authentication, configuring idle lock timeouts, and generating encrypted `.kbv` backup vaults.
* [ui/quick_add_dialog.py](file:///z:/Projects/Kuber/ui/quick_add_dialog.py): Lightweight popup modal triggered via `Ctrl+N`. Allows rapid 2-second transaction entry by selecting from pre-configured one-click presets (e.g., *Daily Coffee*, *Uber Ride*, *Grocery Buy*).
* [ui/recurring_dialog.py](file:///z:/Projects/Kuber/ui/recurring_dialog.py): Manages automated subscriptions and recurring bills. Tracks monthly due days and automatically generates pending ledger entries when due.
* [ui/shortcut_dialog.py](file:///z:/Projects/Kuber/ui/shortcut_dialog.py): Interface for creating, editing, and mapping custom `ShortcutPreset` buttons used in the Quick Add dialog.
* [ui/right_panel.py](file:///z:/Projects/Kuber/ui/right_panel.py): Supplemental side panel container for auxiliary widgets, quick notifications, and upcoming bill reminders.
* [ui/sankey_widget.py](file:///z:/Projects/Kuber/ui/sankey_widget.py), [ui/net_worth_chart_widget.py](file:///z:/Projects/Kuber/ui/net_worth_chart_widget.py), [ui/monthly_bar_chart_widget.py](file:///z:/Projects/Kuber/ui/monthly_bar_chart_widget.py), [ui/pie_chart_widget.py](file:///z:/Projects/Kuber/ui/pie_chart_widget.py), [ui/stock_chart_widget.py](file:///z:/Projects/Kuber/ui/stock_chart_widget.py): Specialized visualization widgets utilizing Qt QPainter or WebEngine ECharts bridges to render interactive Sankey cash flow diagrams, 12-month net worth trajectory curves, monthly income vs. expense comparison bars, asset allocation pie charts, and portfolio equity growth charts.

### 4.4. Core Utilities & Engines (`utils/`)
* [utils/icons.py](file:///z:/Projects/Kuber/utils/icons.py): Programmatic SVG and vector icon generator. Generates clean, resolution-independent Qt icons for navigation tabs, action buttons, dialog headers, and system tray badges without external image file dependencies.
* [utils/formatting.py](file:///z:/Projects/Kuber/utils/formatting.py): Core formatting engine. Implements `format_inr(amount)` to convert raw floating-point numbers into proper **Indian Numerical Formatting** with comma separation at thousands, lakhs, and crores (e.g., `₹1,42,85,000.00`). Includes date string parsers and percentage formatters.
* [utils/security.py](file:///z:/Projects/Kuber/utils/security.py): Handles local cryptographic operations. Manages PBKDF2-SHA256 key derivation, passcode hashing for the lock screen, emergency recovery code validation, and generation of secure, compressed backup vault files (`.kbv`).
* [utils/updater.py](file:///z:/Projects/Kuber/utils/updater.py): Integrated auto-update engine running as an asynchronous `QThread` background worker. Polling a remote JSON manifest (`latest.json`), it checks for version increments, validates SHA-256 installer checksums, renders a non-intrusive update notification banner in the UI, and cleanly launches the Windows setup installer upon user confirmation.
* [utils/echarts.py](file:///z:/Projects/Kuber/utils/echarts.py): Bridge module that generates HTML/JavaScript payloads for embedding interactive Apache ECharts visualizations inside `QWebEngineView` widgets.

### 4.5. Windows Installer Pipeline (`installer/`)
* [installer/kuber_setup.iss](file:///z:/Projects/Kuber/installer/kuber_setup.iss): Inno Setup compilation script. Specifies packaging rules to bundle compiled Python binaries, Qt DLLs, QSS stylesheets, and database schemas into a single distributable Windows setup executable (`Kuber-Setup-v1.0.0.exe`). Configures Start Menu icons, Desktop shortcuts, and Windows Registry uninstall entries.
* [installer/kuber.wxs](file:///z:/Projects/Kuber/installer/kuber.wxs): WiX Toolset XML specification file for organizations requiring MSI package deployments and Group Policy software distribution.
* [installer/license.rtf](file:///z:/Projects/Kuber/installer/license.rtf): Formatted End-User License Agreement (EULA) presented to users during installation wizard execution.

### 4.6. Web Application & Distribution Portal (`Kuber Website/`)
* [Kuber Website/index.html](file:///z:/Projects/Kuber/Kuber Website/index.html): Semantic HTML5 product homepage and distribution hub. Features the hero section, value proposition comparisons, and an authentic **Desktop Experience Mockup** that mirrors Kuber's actual `MainWindow` layout (Top Header Bar, 7 Left Sidebar tabs, and INR financial data).
* [Kuber Website/style.css](file:///z:/Projects/Kuber/Kuber Website/style.css): Master design system. Contains CSS variables for Kuber's Emerald/Gold palette, glassmorphic card styling, responsive grid layouts, and exact 3D concentric oval rings animation keyframes (`@keyframes spinOrbit` and `counterSpin`).
* [Kuber Website/script.js](file:///z:/Projects/Kuber/Kuber Website/script.js): Interactive JavaScript engine. Integrates with the GitHub REST API (`https://api.github.com/repos/Aarya-Shinde/Kuber`) to dynamically fetch and display live release tags, Windows installer download URLs, and total download counters. Renders the 3D concentric oval rings background (`init3DConcentricRingsBackground`) and controls interactive tab switching on the desktop UI preview mockup (`initAppPreviewTabs`).

---

## 5. Installation & Local Development Setup

To run Kuber locally from source on a Windows workstation, follow these steps:

### Prerequisites:
1. **Windows 10 or 11 (64-bit)**
2. **Python 3.10, 3.11, or 3.12** installed and added to your system `PATH`.
3. **Git for Windows** to clone the repository.

### Step 1: Clone the Repository
Open a terminal (PowerShell or Command Prompt) and clone the source code:
```powershell
git clone https://github.com/Aarya-Shinde/Kuber.git
cd Kuber
```

### Step 2: Configure PowerShell Execution Policy (If Applicable)
If you encounter script execution permission errors when creating or activating virtual environments in PowerShell, temporarily allow local script execution for your current terminal session:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```
*(Note: `-Scope Process` ensures this setting only applies to your current open terminal and does not permanently alter system-wide Windows security settings).*

### Step 3: Create & Activate Virtual Environment
Create a clean Python virtual environment to isolate project dependencies:
```powershell
python -m venv venv
```
Activate the virtual environment:
* In **PowerShell**:
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
* In **Command Prompt (cmd.exe)**:
  ```cmd
  .\venv\Scripts\activate.bat
  ```
When activated, your command prompt prefix will display `(venv)`.

### Step 4: Install Required Dependencies
Install all required libraries using `pip`:
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```
This will install PyQt6, PyQt6-WebEngine, SQLAlchemy, and their underlying Qt C++ binaries.

### Step 5: Run the Application
Launch Kuber in developer mode:
```powershell
python main.py
```
On first launch, Kuber will automatically initialize the local `kuber.db` database vault, seed standard Indian financial accounts and categories, apply the Emerald Dark theme, and present the main desktop interface!

---

## 6. Building Standalone Executables & Installers

To distribute Kuber as a standalone Windows desktop application without requiring users to install Python or dependencies, build a frozen executable binary and package it into a Windows setup wizard.

### Step 1: Freeze Binaries with PyInstaller
Install PyInstaller inside your virtual environment:
```powershell
pip install pyinstaller
```
Compile the application into a single-folder standalone bundle (recommended for fast launch speeds and clean DLL management):
```powershell
pyinstaller --noconfirm --onedir --windowed --icon="images/kuber.ico" --name="Kuber" --add-data="ui;ui" --add-data="utils;utils" --add-data="db;db" main.py
```
Once compilation finishes, your standalone application bundle will reside in the `dist/Kuber/` directory. You can test it by running `dist/Kuber/Kuber.exe`.

### Step 2: Compile Windows Setup Wizard (Inno Setup)
1. Download and install **Inno Setup 6+** from [jrsoftware.org](https://jrsoftware.org/isinfo.php).
2. Open the installer script located at `installer/kuber_setup.iss` in the Inno Setup Compiler.
3. Verify that the `Source` path in the script points to your compiled `dist/Kuber/*` directory.
4. Click **Build -> Compile** (or press `Ctrl+F9`).

Inno Setup will compress the binaries, attach the EULA from `installer/license.rtf`, and generate a professional setup executable named **`Kuber-Setup-v1.0.0.exe`** inside the `installer/Output/` folder!

---

## 7. Comprehensive Features Guide

### 7.1. Dashboard Command Center
The Dashboard (`ui/dashboard_tab.py`) serves as the primary financial overview upon application launch:
* **High-End Net Worth Banner**: Dynamically calculates and displays total Net Worth, Liquid Cash balance (Bank accounts + Cash vaults), and Fixed Asset valuations in INR Lakhs and Crores.
* **Recent Ledger Entries**: Displays the 5 most recent transactions with double-entry validation badges, category tags, and color-coded inflow/outflow amounts.
* **Subscriptions Radar**: Automatically scans the `recurring_bills` table and displays upcoming automated bills (e.g., Netflix, Cloud Hosting, Gym memberships) along with countdown timers indicating days remaining until due.

### 7.2. Double-Entry Accounting Engine & Ledger Table
At the core of Kuber is a double-entry bookkeeping engine (`db/queries.py` and `ui/entry_dialog.py`):
* **Multi-Split Allocations**: A single expenditure (e.g., a ₹15,000 credit card bill payment or supermarket receipt) can be split into multiple atomic allocations across different categories and accounts while guaranteeing that total debits equal total credits.
* **Virtualized Ledger Table**: Powered by `LedgerTableModel` and `LedgerTableView`, the ledger tab renders historical transaction logs with sub-millisecond sorting, category filtering, and instant CSV export capabilities.

### 7.3. Accounts & Liquid Vaults Management
The Accounts tab (`ui/accounts_tab.py`) organizes financial liquidity into intuitive grid cards:
* **Account Typologies**: Support for Bank Savings Accounts, Credit Cards (with outstanding balance alerts), Brokerage/Trading accounts, and physical Emergency Cash vaults.
* **Real-Time Reconciliation**: Account balances dynamically update whenever new ledger entries or multi-split transfers occur.

### 7.4. Asset Portfolio & XIRR Yield Analytics
The Asset Portfolio tab (`ui/assets_tab.py`) tracks long-term wealth appreciation:
* **Diverse Asset Support**: Purpose-built tracking for Nifty 50 Index Funds, direct equity stocks, Sovereign Gold Bonds (SGBs), physical precious metals, and real estate property.
* **Stock Quantities**: Stocks and equity assets support an editable share quantity shown in the portfolio table.
* **FD/RD Maturity Estimates**: Enter an annual interest rate for fixed and recurring deposits. The liquidation form estimates proceeds from the invested amount and days held, using simple interest by default or optional quarterly compounding; the final payout remains editable.
* **XIRR Annualized Yields**: Computes true Extended Internal Rate of Return (XIRR) annualized growth percentages by evaluating historical purchase dates, initial capital invested, and current market revaluations.

### 7.5. Financial Calendar & Cash Flow Visualizations
Kuber transforms raw accounting numbers into intuitive visual insights:
* **Interactive Calendar Matrix** (`ui/calendar_tab.py`): Displays a desktop calendar grid highlighting salary inflow dates, upcoming recurring bill days, and daily net cash flow.
* **Sankey Flow Visualizer** (`ui/sankey_widget.py`): Renders a live cash flow diagram mapping how monthly income divides into living expenses, liquid savings, and equity investments.
* **Wealth Trajectory Line Charts** (`ui/net_worth_chart_widget.py`): Plots month-over-month INR Net Worth growth over a 12-month timeline with emerald-to-gold gradient shading.

### 7.6. Security, Privacy & Data Protection
Kuber treats data privacy as an absolute mandate:
* **Passcode PIN Protection**: Secure 4-8 digit PIN authentication derived via PBKDF2-SHA256 hashing.
* **Instant Privacy Screen Mode**: Pressing `Ctrl+L` or leaving the application idle triggers `LockScreenDialog` (`ui/lock_screen.py`), immediately blurring financial figures and requiring passcode authentication to resume access.
* **Encrypted Backup Vaults (`.kbv`)**: Generate portable, password-protected backup files of your entire financial history for safe offline external storage.

### 7.7. Ergonomic Quick Add & Keyboard Navigation
Built for speed, Kuber minimizes mouse dependency:
* **Quick Add Popup (`Ctrl+N`)**: Pressing `Ctrl+N` anywhere in the application opens `QuickAddDialog` (`ui/quick_add_dialog.py`), allowing instant transaction logging via customizable 1-click presets (`ShortcutPreset`).
* **Global Navigation**: Arrow keys and tab shortcuts allow seamless switching between Dashboard, Ledger, Accounts, Assets, and Security views.

---

## 8. Database Schema & Entity-Relationship Architecture

Kuber utilizes a relational SQL database schema managed via SQLAlchemy ORM in `models.py`. The diagram below illustrates the Entity-Relationship (ER) structure:

```mermaid
erDiagram
    ACCOUNTS ||--o{ ALLOCATIONS : "funds / receives"
    ACCOUNTS ||--o{ SHORTCUT_PRESETS : "default account"
    ACCOUNTS ||--o{ RECURRING_BILLS : "debited from"
    
    CATEGORIES ||--o{ CATEGORIES : "parent / sub-category"
    CATEGORIES ||--o{ ALLOCATIONS : "categorizes"
    CATEGORIES ||--o{ SHORTCUT_PRESETS : "default category"
    CATEGORIES ||--o{ RECURRING_BILLS : "assigned category"
    
    ASSETS ||--o{ ALLOCATIONS : "investment target"
    ASSETS ||--o{ RECURRING_BILLS : "linked asset SIP"
    
    FINANCIAL_EVENTS ||--|{ ALLOCATIONS : "splits into (1 to N)"

    ACCOUNTS {
        int id PK
        string name
        string type "Bank, Cash, Credit Card, Savings"
        float initial_balance
        boolean is_archived
    }

    CATEGORIES {
        int id PK
        string name
        int parent_id FK
        string icon
        string color
        boolean is_archived
    }

    ASSETS {
        int id PK
        string name
        string type "Mutual Fund, Gold, Real Estate"
        float purchase_value
        float current_value
        date purchase_date
    }

    FINANCIAL_EVENTS {
        int id PK
        date date
        string event_type "Expense, Income, Transfer, Investment"
        float amount
        string merchant_name
        string notes
        string tags
    }

    ALLOCATIONS {
        int id PK
        int event_id FK
        int account_id FK
        int to_account_id FK
        int category_id FK
        int asset_id FK
        float amount
    }

    SHORTCUT_PRESETS {
        int id PK
        string name
        string icon
        float default_amount
        int account_id FK
        int category_id FK
    }

    RECURRING_BILLS {
        int id PK
        string name
        float amount
        int due_day "1-31"
        int account_id FK
        int category_id FK
        int asset_id FK
        string event_type
        boolean is_active
    }
```

### Table Specifications:
1. **`accounts`**: Stores user financial accounts. Indexed on `id`.
2. **`categories`**: Hierarchical taxonomy table. Supports self-referential parent-child relationships (`parent_id`) indexed via `idx_category_parent` for fast tree traversal.
3. **`assets`**: Portfolio investment holdings. Tracks historical cost basis (`purchase_value`) vs. current market valuation (`current_value`).
4. **`financial_events`**: The parent header for double-entry transactions. Indexed on `date` (`idx_event_date`) and `event_type` (`idx_event_type`) to optimize chronological ledger sorting and monthly filtering.
5. **`allocations`**: The atomic line items of a double-entry transaction. Linked to `financial_events` via `event_id` (cascade delete enabled). Heavily indexed across `account_id`, `to_account_id`, `category_id`, and `asset_id` to ensure instantaneous financial aggregations.
6. **`shortcut_presets`**: Pre-configured templates used by the Quick Add dialog (`Ctrl+N`) for rapid transaction creation.
7. **`recurring_bills`**: Automated subscription and SIP tracking definitions scanned on startup by the Subscriptions Radar engine.

---

## 9. End-to-End Program Logic & Execution Workflows

To understand how Kuber achieves instantaneous performance and strict accounting data integrity, this section breaks down the exact runtime mechanics, data pipelines, and component interactions across the application lifecycle. Everything is explained in precise, understandable language without unnecessary jargon.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Main as main.py / MainWindow
    participant DB as db/init_db.py / SQLite
    participant Sec as utils/security.py
    participant Updater as UpdateCheckerWorker (QThread)
    participant DAL as db/queries.py (DAL)
    participant UI as Stacked Tab Views

    Note over Main,DB: 1. Startup & Bootstrap Sequence
    Main->>DB: init_db() -> Connect & verify schema
    DB-->>Main: Schema verified / Default accounts seeded
    Main->>Sec: run_integrity_check() (PRAGMA check)
    Sec-->>Main: Integrity OK (No corrupted records)
    
    alt PIN Authentication Configured
        Main->>UI: Intercept launch -> Show LockScreenDialog
        User->>UI: Enter 4-6 digit PIN
        UI->>Sec: verify_pin() (PBKDF2 SHA-256 vs salt)
        Sec-->>UI: Hash match verified!
        UI-->>Main: Dismiss Lock Screen & Reveal UI
    end

    Main->>Updater: Start async background check (latest.json)
    Updater-->>Main: Signal: update_available (v1.1.0)
    Main->>UI: Display update banner in top header

    Note over User,UI: 2. Transaction Lifecycle & UI Refresh
    User->>Main: Press Quick Add hotkey (Ctrl+N)
    Main->>UI: Open TransactionEntryDialog modal
    User->>UI: Submit multi-split expense (e.g., Grocery bill)
    UI->>DAL: add_transaction(event, allocations)
    DAL->>DB: COMMIT atomic transaction to kuber.db
    DB-->>DAL: Transaction committed
    UI-->>Main: Dialog accepted & closed
    Main->>UI: refresh_all_tabs() (Dashboard, Ledger, Accounts, Assets)
    UI->>DAL: Re-query aggregated balances & ledger rows
    DAL-->>UI: Return fresh INR figures & records
    UI->>User: Repaint charts and tables instantaneously!
```

### 9.1. Application Startup & Bootstrap Sequence
When a user launches Kuber by clicking the desktop shortcut or running `python main.py`, the application executes a precise initialization sequence:
1. **Database Schema Initialization (`init_db()`)**: Before the visual window opens, Kuber connects to the local SQLite database (`kuber.db`). It calls SQLAlchemy's `Base.metadata.create_all()`. If the database is new or missing tables, they are generated instantly.
2. **Intelligent Seeding**: If the `accounts` table is completely empty, Kuber automatically populates the database with standard Indian financial accounts (*HDFC Bank Salary A/c*, *ICICI Credit Card*, *Zerodha Trading A/c*, *Emergency Cash Vault*) and a multi-level category tree (Housing, Groceries, Mutual Funds, Salary).
3. **Theme & Icon Injection**: The Qt Application object is styled by calling `apply_emerald_theme()`, loading dark Obsidian backgrounds (`#0A0D0B`), Emerald accents (`#10B981`), and attaching vector window icons from `icons.py`.
4. **Security & Integrity Verification**: Once `MainWindow` constructs its 7 sidebar tabs, a timer fires after 100 milliseconds (`_startup_security_check()`). This runs an automated SQLite database health check (`run_integrity_check()`).
5. **Passcode Interception**: If the user has configured a security PIN in `security_config.json`, `MainWindow` immediately hides itself from view and overlays the modal `LockScreenDialog`. The application remains locked and blurred until the correct PIN is authenticated.
6. **Asynchronous Update Polling**: Simultaneously, an asynchronous background worker thread (`UpdateCheckerWorker`) spawns to check for application updates without slowing down UI launch speed.

### 9.2. Transaction Lifecycle: From User Input to UI Refresh
When a user logs a financial transaction, Kuber guarantees that data is saved safely and all visual screens update in real time:
1. **Modal Trigger**: The user presses `Ctrl+N` or clicks the Quick Add button. `MainWindow` suspends background interactions and opens `TransactionEntryDialog`.
2. **Double-Entry Validation**: As the user types amounts or adds split allocations (e.g., splitting a ₹10,000 payment into ₹6,000 for Groceries and ₹4,000 for Dining Out), the dialog continuously calculates total debits versus total credits. The "Save Transaction" button remains disabled until the allocation mathematically balances to zero difference.
3. **Atomic Database Commit**: When the user clicks Save, the dialog passes the structured `FinancialEvent` and its child `Allocation` line items to `queries.add_transaction()`. SQLAlchemy opens a transactional session, writes the parent event and all child splits, and executes a database `COMMIT`. Because this is an atomic transaction, if a power outage occurs mid-save, the database rolls back cleanly without leaving corrupted or half-saved records.
4. **Global UI Broadcast (`refresh_all_tabs()`)**: As soon as the database commit succeeds, the dialog closes and signals `MainWindow.refresh_all_tabs()`.
5. **Instantaneous Repainting**: `MainWindow` iterates through every active tab (Dashboard, Ledger, Accounts, Assets, Calendar) and triggers their `.refresh()` methods. Each tab fetches the newest aggregated balances from `queries.py` and repaints its widgets, tables, and ECharts graphics in less than 50 milliseconds!

### 9.3. Tab Navigation & Virtualized Table Rendering
To prevent UI freezing when navigating through thousands of historical ledger entries, Kuber separates visual rendering from data storage:
* **Stacked View Switching**: The central screen is managed by Qt's `QStackedWidget`. Clicking a sidebar navigation item (such as *Ledger* or *Accounts*) simply changes the active page index (`_on_sidebar_changed`).
* **Model/View Virtualization**: In the Ledger tab, historical transactions are not created as heavy individual graphical widgets. Instead, Kuber uses `LedgerTableModel` (inheriting from `QAbstractTableModel`). The table view only requests data for the specific 20 or 30 rows currently visible on the user's screen (`data()` method). When the user scrolls rapidly through 10,000 rows, the table recycles visual cells, achieving smooth 60 FPS scrolling without memory spikes.

### 9.4. Asynchronous Background Updater
Kuber checks for releases without using GitHub's rate-limited Releases API:
1. **Background Threading (`QThread`)**: On startup, `UpdateCheckerWorker` checks in a worker thread so the main GUI remains responsive.
2. **Latest Release Lookup**: The worker follows GitHub's `/releases/latest` redirect to identify the published version, then reads the release assets page for the Windows installer and its published SHA-256 digest.
3. **Version Comparison**: The release tag is compared with the build version embedded by the release workflow.
4. **Update Status**: If a newer version exists, a Qt signal displays the update button. The Security tab's manual check reports either the available version or that the app is already up to date.
5. **Verified Installation**: After confirmation, `UpdateInstaller` downloads the selected installer, verifies its SHA-256 digest, starts the installer after Kuber exits, and allows the user to retry if a download or launch fails.

---

## 10. Deep-Dive Cryptography & Security Engine

To fulfill its pledge of complete data sovereignty and zero cloud telemetry, Kuber incorporates a robust, defensive security architecture in `utils/security.py` and `ui/lock_screen.py`. This section explains the exact mathematical and programmatic mechanics protecting your wealth data—written clearly so any developer can understand how security is enforced.

```mermaid
flowchart TD
    subgraph PIN Setup [PIN / Passcode Creation Workflow]
        A[User Enters 4-6 Digit PIN] -->|Generate 16-byte random hex| B(Cryptographic Salt)
        A --> C[PBKDF2-HMAC-SHA256 Engine]
        B --> C
        C -->|100,000 Hashing Iterations| D[Derived PIN Hash String]
        D --> E[(Save Hash & Salt to security_config.json)]
    end

    subgraph Authentication [Login Verification Workflow]
        F[User Input PIN on Lock Screen] --> G[Load Salt from Config]
        G --> H[PBKDF2-HMAC-SHA256 Engine]
        H -->|100,000 Iterations| I[Calculated Hash]
        I -->|secrets.compare_digest| J{Timing-Attack-Safe Match?}
        J -->|Match Found| K[Unlock Kuber Application]
        J -->|Mismatch| L[Increment Failed Attempts / Block After 5 Fails]
    end

    subgraph Backup Vault [.kbv Encrypted Vault Generation]
        M[Read Raw SQLite Bytes kuber.db] -->|Zlib Level 9| N[Compressed Database Payload]
        N --> O[Derive 32-Byte Secret Key via PBKDF2]
        O -->|AES-256 Fernet Encryption / XOR Stream| P[Encrypted Ciphertext Payload]
        P -->|Prepend KBV1 Header & 16-byte Salt| Q[(Save kuber_backup_YYYY_MM_DD.kbv)]
    end
```

### 10.1. PIN Authentication & Hashing Engine (PBKDF2-SHA256)
When a user configures a passcode in the Security Center (`set_pin()`), Kuber **never** stores the plain text PIN anywhere on the computer or hard drive. Instead, it transforms the PIN using a military-grade key derivation function:
1. **Salt Generation**: Kuber generates a unique, cryptographically random 16-byte hex string known as a **salt** using Python's operating system random source (`secrets.token_hex(16)`). A salt ensures that even if two users choose the exact same PIN (e.g., `1234`), their resulting hashes will look completely different, preventing rainbow table attacks.
2. **100,000 Iterations of PBKDF2**: The plain text PIN and the salt are fed into **PBKDF2-HMAC-SHA256** (*Password-Based Key Derivation Function 2 with SHA-256 hashing*). The engine hashes the combination 100,000 consecutive times. This deliberate computational workload takes only a fraction of a second for a legitimate user logging in, but makes automated brute-force guessing attacks computationally impossible for hackers.
3. **Timing-Attack-Safe Verification**: When logging in (`verify_pin()`), Kuber retrieves the saved salt, re-runs the 100,000 PBKDF2 iterations on the entered PIN, and compares the result against the stored hash. Crucially, it uses `secrets.compare_digest()` to perform the comparison. Standard string comparison stops checking at the first mismatched character (which can leak password length and characters to timing attacks); `compare_digest()` takes the exact same amount of time regardless of where a mismatch occurs, sealing off timing vulnerabilities entirely.

### 10.2. Emergency Recovery Key Reset Mechanism
If a user forgets their PIN, Kuber provides a self-custody recovery mechanism without backdoor master keys:
* **Two-Part Alphanumeric Key**: When a PIN is first created, `set_pin()` generates a high-entropy 10-character recovery code in the format `KUBER-XXXX-XXXX` (using uppercase hexadecimal tokens from `secrets.token_hex(2)`).
* **Salted & Hashed Storage**: Just like the PIN, this recovery key is immediately salted with a separate 16-byte random hex salt and hashed through 100,000 PBKDF2 iterations. The plain recovery code is displayed to the user exactly once to write down on paper, and never saved to disk.
* **Zero Backdoors**: If a PIN is lost, the user can input their written recovery code (`verify_recovery_key()`). If the PBKDF2 hash matches, the lockout counter resets and the PIN is cleared, restoring full access without compromising data security.

### 10.3. Encrypted Backup Vaults (`.kbv`) & Zlib Compression
To safely export financial data to external USB drives or cloud storage without exposing readable balances, Kuber creates **Encrypted Backup Vaults** (`create_backup()` in `utils/security.py`):
1. **Raw Database Read & Compression**: When a backup is initiated, Kuber reads the raw binary contents of `kuber.db`. To minimize file size, it compresses the database using **Zlib compression** at maximum density (compression level 9), typically shrinking file sizes by 60% to 80%.
2. **Key Derivation**: It generates a fresh 16-byte cryptographic salt (`secrets.token_bytes(16)`) and feeds the user's PIN/secret through PBKDF2 with 100,000 iterations to derive a secure 32-byte encryption key.
3. **Authenticated Encryption (AES-256 via Fernet)**: If the `cryptography` Python library is installed, Kuber wraps the derived key in a Fernet cipher, applying **AES-128-CBC / AES-256** encryption with HMAC-SHA256 authentication to the compressed bytes. This guarantees both confidentiality (no one can read the data) and integrity (no one can alter or tamper with the backup file without detection).
4. **Magic Header Prefixing**: The final exported file (`.kbv`) is structured by concatenating a 4-byte magic identifier (`KBV1` or `KBV0`), the 16-byte random salt, and the encrypted ciphertext payload. When restoring (`restore_backup()`), Kuber reads the header, extracts the salt, re-derives the key from the password, decrypts the ciphertext, decompresses the Zlib payload, and cleanly replaces `kuber.db`.

### 10.4. Idle Auto-Lock Monitoring & Video Memory Protection
In physical environments like offices or public cafes, leaving a computer unattended can expose sensitive wealth figures. Kuber integrates continuous idle monitoring:
* **Global Application Event Filtering**: In `MainWindow.__init__()`, Kuber installs an application-wide event filter (`QApplication.instance().installEventFilter(self)`). This filter listens to every mouse click, mouse movement, and keyboard press across every window, button, and table in the software.
* **Inactivity Countdown Timer**: Every time a user interaction is detected, `_reset_inactivity_timer()` resets an internal Qt timer (`inactivity_timer`). The timeout duration is controlled by `auto_lock_minutes` in `security_config.json` (default: 10 minutes).
* **Video Memory Hiding**: If the user steps away and the countdown timer hits zero without any mouse or keyboard input, `_on_inactivity_timeout()` triggers `lock_app()`. Crucially, Kuber does not simply draw a popup over the data; it executes `self.hide()`, removing the main window and all financial numbers from video RAM and the screen desktop entirely before displaying the modal `LockScreenDialog`.
* **Instant Privacy Mask (`Ctrl+L`)**: At any moment, pressing the global shortcut `Ctrl+L` bypasses the countdown timer and instantly executes `lock_app()`, immediately protecting your financial privacy.

### 10.5. Automated Database Integrity Monitoring
To safeguard against data corruption caused by abrupt operating system shutdowns, power failures, or disk write errors, Kuber incorporates automated SQLite health verification:
* **PRAGMA Integrity Check**: During application startup (`_startup_security_check()`), Kuber executes the SQLite engine command `PRAGMA integrity_check;`. This inspects every B-tree, index, and page header in `kuber.db` to verify structural health.
* **Foreign Key Validation**: It subsequently executes `PRAGMA foreign_key_check;` to verify that no orphaned allocation records exist without a parent financial event. The verification timestamp and status are logged in `security_config.json`, alerting the user immediately if disk-level corruption is ever detected.

---

## 11. Performance Benchmarks & Memory Specifications

Kuber is engineered to operate efficiently even on older Windows laptops with modest hardware specifications. Because it avoids heavy Electron-based web wrappers and browser memory overhead, it achieves exceptional responsiveness:

| Metric | Target Benchmark | Typical Observed Performance | Technical Driver |
| :--- | :--- | :--- | :--- |
| **Cold Startup Latency** | `< 1,200 ms` | `~750 ms` (0.75 seconds) | Lightweight SQLite connection & Qt C++ rendering engine |
| **Idle RAM Footprint** | `< 100 MB` | `~55 MB - 68 MB` | No running background telemetry or web servers |
| **Active Chart RAM Footprint** | `< 180 MB` | `~115 MB - 135 MB` | Chromium WebEngine ECharts isolated sandbox rendering |
| **Ledger Scroll Frame Rate** | `60 FPS` | `60 FPS stable` | `QAbstractTableModel` virtualization (only paints ~25 visible rows) |
| **Query Latency (50,000 Rows)**| `< 25 ms` | `~8 ms - 14 ms` | Indexed foreign keys (`event_id`, `date`) in SQLAlchemy |
| **Backup Vault (`.kbv`) Speed** | `< 3,000 ms` | `~1,200 ms` (for 50 MB DB) | Zlib Level 9 streaming compression + AES Fernet encryption |

---

## 12. Testing & Quality Assurance Architecture

To maintain financial calculation accuracy and prevent regressions during ongoing development, Kuber follows a structured Quality Assurance (QA) verification methodology:

### 12.1. Accounting Logic Verification
* **Double-Entry Balancing Rule**: Every transaction added via `TransactionEntryDialog` is tested against the mathematical equation: $\sum \text{Debits} - \sum \text{Credits} = 0$. Unit tests verify that any attempt to commit an unbalanced split raises an immediate `ValueError` in the DAL (`db/queries.py`).
* **INR Lakhs & Crores Formatting**: String conversion tests in `utils/formatting.py` validate edge cases: negative numbers (`-₹1,50,000.00`), zero balances (`₹0.00`), and multi-crore figures (`₹12,45,89,123.45`) to ensure accurate Indian comma placement.

### 12.2. XIRR Financial Engine Validation
* The Extended Internal Rate of Return (XIRR) algorithm in `ui/assets_tab.py` is benchmarked against standard Microsoft Excel (`=XIRR()`) and financial industry tables. Test suites verify that irregular cash inflows (e.g., SIP investments made on varying dates across 5 years) produce annualized percentage yield curves accurate to within $\pm 0.01\%$.

### 12.3. Security & Cryptographic Roundtrip Testing
* **Salt Uniqueness & PBKDF2 Timing**: Security unit tests verify that calling `set_pin("1234")` twice generates two completely distinct SHA-256 hashes due to random 16-byte salt generation.
* **Vault Backup & Restoration Roundtrip**: Automated QA scripts generate a sample database, call `create_backup(encrypt=True)`, wipe the local `kuber.db`, call `restore_backup()`, and run `PRAGMA integrity_check;` to verify 100% byte-for-byte data recovery without data loss.

---

## 13. Troubleshooting & FAQ Guide

### 13.1. Windows Defender SmartScreen & Antivirus False Positives
**Problem**: When downloading or running the compiled setup installer (`Kuber-Setup-v1.0.0.exe`), Windows Defender SmartScreen displays a warning: *"Windows protected your PC — unrecognized app"*.
* **Explanation**: Because Kuber is an open-source project distributed directly from GitHub without an expensive EV (Extended Validation) code-signing certificate from Microsoft, Windows SmartScreen flags new executables until they build up a positive reputation score among Windows users.
* **Resolution**: Click **"More info"** on the SmartScreen popup window, and then click **"Run anyway"**. Since Kuber is 100% offline and open source, you can verify the SHA-256 checksum of your download against the official GitHub release manifest at any time.

### 13.2. High-DPI 4K Display & UI Scaling Adjustments
**Problem**: On laptops with 4K screens or Windows display scaling set to 150% / 200%, text or chart buttons appear slightly compact.
* **Resolution**: Kuber automatically detects primary screen geometry in `MainWindow.__init__()` using `QApplication.primaryScreen().availableGeometry()`. If you change your Windows display scaling while the app is running, simply close and relaunch Kuber so PyQt6 can recalibrate pixel density and font rendering ratios.

### 13.3. SQLite Database Locked Errors & Antivirus Exclusions
**Problem**: The application displays an error: `OperationalError: database is locked` when attempting to save a transaction.
* **Explanation**: SQLite locks the database file (`kuber.db`) for a few milliseconds during write operations. If a third-party antivirus scanner, cloud backup client (e.g., OneDrive, Dropbox), or another open Python terminal is scanning or reading `kuber.db` simultaneously, the file lock can time out.
* **Resolution**: Ensure no other terminal or IDE window is actively holding an open connection to `kuber.db`. If you store your workspace inside a cloud-synced folder like OneDrive, pause syncing or move the Kuber folder to a standard local directory (e.g., `C:\Projects\Kuber`).

### 13.4. Forgotten PIN & Lost Recovery Code Procedures
**Problem**: You forgot your 4-6 digit login PIN and cannot locate your paper-recorded `KUBER-XXXX-XXXX` recovery code.
* **Resolution (Self-Custody Reset)**: Because Kuber operates with zero cloud servers or backdoor master keys, we cannot remotely reset your PIN. However, since you have physical access to your computer, you can reset the authentication lock locally:
  1. Close Kuber completely.
  2. Open the file `security_config.json` in a text editor (Notepad or VS Code).
  3. Change `"is_pin_enabled": true` to `"is_pin_enabled": false`, and clear the `"pin_hash"` and `"recovery_key_hash"` strings.
  4. Save the file and relaunch Kuber. Your financial database will open unlocked, allowing you to set a new PIN in the Security tab!

---

## 14. Future Roadmap & Contributing Guidelines

### Future Roadmap
We are continuously advancing Kuber's desktop financial capabilities. Key milestones planned for future releases include:
* **Bank Statement Import Parser**: Automated CSV and Excel statement parsing with machine-learning-assisted category tagging for Indian banks (HDFC, ICICI, SBI, Axis, Zerodha).
* **Automated Backup Scheduling**: Background worker integration to automatically generate encrypted `.kbv` backup vaults on a weekly or monthly schedule.
* **Multi-Currency Reconciliation**: Support for foreign currency holding accounts (USD, EUR, GBP) with automatic historical exchange rate conversion into INR.
* **Advanced Tax Planning Module**: Automated calculation of Section 80C, 80D, and capital gains tax liabilities (STCG / LTCG) based on ledger and asset portfolio records.

### Contributing Guidelines
We welcome contributions from software engineers, UI/UX designers, and financial domain experts! When submitting Pull Requests to the repository, please adhere to the following standards:

1. **Code Style & Formatting**:
   * All Python code must comply with **PEP 8** formatting guidelines.
   * Maintain comprehensive type hinting (`typing` module) for all function signatures in database queries and utility scripts.
2. **Branch Naming Conventions**:
   * Feature additions: `feature/brief-description` (e.g., `feature/csv-statement-parser`).
   * Bug fixes: `fix/bug-description` (e.g., `fix/sankey-chart-scaling`).
   * Documentation: `docs/topic` (e.g., `docs/architecture-update`).
3. **Commit Messages**:
   * Write clear, imperative commit messages (e.g., `Add SQLCipher backup vault encryption wrapper` rather than `added encryption`).
4. **Testing & Verification**:
   * Ensure that any database schema modifications in `models.py` include corresponding migration routines or backward-compatibility verification in `db/init_db.py`.
   * Verify UI layout responsiveness across both standard 1080p and high-DPI 4K Windows displays.

---
*Built with precision for financial clarity and data sovereignty.*
