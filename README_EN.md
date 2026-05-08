# Antimicrobial Resistance Crisis Desktop Simulation

A turn-based serious game: players (clinical pharmacists/department heads) act as decision-makers in the drug-resistant bacteria transmission chain, influencing resistance rate changes through medication choices.

## Project Overview

This project is an antimicrobial management training tool for medical professionals, using a desktop simulation format to let participants understand antimicrobial management constraints without bearing real consequences.

**Minimum Demo Goal**: 3 strains × 3 departments matrix, 10 rounds of medication selection → resistance rate visualization

## Core Features

- **Turn-based Strategy Game**: Players select medication plans for patients each round
- **Dynamic Resistance Rate Changes**: Real-time updates of resistance rates for each department/strain based on medication habits
- **Antimicrobial Management Rules**: DDD limits, prescription permissions, drug restrictions, and other real-world rules
- **Visual Result Analysis**: Generate resistance rate change charts and medication habit analysis after the game ends

## Tech Stack

- Python 3.8+
- PyGame 2.0+ (GUI)
- Matplotlib 3.5+ (data visualization)
- Pure CLI version (runs without GUI)

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run CLI Version

```bash
python -m antibi_sim.cli
```

### Run Demo Mode

```bash
python -m antibi_sim.demo
```

### Run GUI Version

```bash
python -m antibi_sim.gui
```

## Game Rules

1. At the start of each round, the system deals an event card (patient admission, culture result, outbreak warning, etc.)
2. Based on the current department's patient situation and resistance rates, the player selects a medication plan
3. The system calculates the impact of this medication on resistance rates
4. After 10 rounds, the game ends and a final report is generated

## Project Structure

```
antibi-sim/
├── antibi_sim/          # Core code
│   ├── models/          # Data models
│   ├── engine/          # Calculation engine
│   ├── rules/           # Rules engine
│   ├── cli/             # Command-line interface
│   ├── gui/             # Graphical interface
│   └── ...
├── data/                # Initial data
│   ├── strains.json     # Strain data
│   ├── departments.json # Department data
│   └── drugs.json       # Drug data
├── tests/               # Unit tests
└── assets/              # Resource files
```

## Built-in Strains

- **MRSA**: Methicillin-resistant Staphylococcus aureus
- **ESBL**: Extended-spectrum beta-lactamase producers
- **CRE**: Carbapenem-resistant Enterobacteriaceae

## Built-in Departments

- ICU
- Respiratory Medicine
- Hepatobiliary Surgery

## Built-in Drug Library

- Penicillins
- Cephalosporins (1st-5th generation)
- Carbapenems
- Vancomycin
- Quinolones
- Aminoglycosides
- Tetracyclines
- Sulfonamides

## Use Cases

- Antimicrobial management training
- Continuing education for clinical pharmacists
- Hospital management decision-making exercises
- Medical informatics teaching demonstrations

## License

MIT License
