# AWS Solutions Architect courses (SAA-C03, SAP-C03): implementation checklist

Branch `feature/aws-sa-courses` in worktree `mitechshots-python`. Push / PR / merge / deploy only with the owner's approval.

## Audit (16 Dec 2026)
- `certifications/aws-solutions-architect-associate/` and `-professional/`: built by `tools/build_certs.py` from `tools/certs.py`
  (SAA, SAP dicts). Sections: readiness, at a glance, domain checklist (`data-chk` ids `d1.1`…), daily goal, 15/30/60-day plan
  (`data-plan` ids `30-5` …, legacy weeks), quiz app (ctx `cert-<slug>`, QUIZC engine, mock = nq questions), flashcards,
  revision notes, my notes, exam-day checklist. Browser state: `MT_P.cert(slug)` {chk, plan, start, len, goal, notes}, quiz `qc`.
- Practice sets: `practice/certification/aws-solutions-architect-associate/` and `-professional/`, 20 questions each (certs.SAA_SET,
  SAP_SET); bank ids `aws-solutions-architect-associate-01..20`, `aws-solutions-architect-professional-01..20` (KEEP).
- Quiz centre `quizzes/aws/`: 55 questions (20 SAA, 20 SAP, 15 AWS DEA) from quizbank.adapt(); engine QUIZC_JS in build_quizzes.py
  (practice/timed, level+topic filters, resume, history, bookmarks, wrong answers, daily, weekly, mock).
- Roadmap `roadmaps/aws-solutions-architect/`; service cards on `cloud.html`; guides `AWS * Reference.html` (20 files, list in
  the brief) + `AWS Revision Sheet Reference.html`, `Streaming Kafka Kinesis Reference.html`, `Kubernetes Reference.html`.
- No existing dedicated guides for EC2, IAM, VPC, Route 53, CloudFront, ELB, Auto Scaling, EBS, EFS, KMS, Organizations,
  Control Tower, CloudWatch (only sections of `AWS Reference.html` / revision sheet).
- Official guides read 16 Dec 2026 → `tools/awscert/syllabus.txt` (SAA 4 domains / 14 tasks; SAP 5 domains / 20 tasks / 115 skills).
  SAA: 65 q (50 scored), 130 min, 720/1000, USD 150. SAP: 75 q (65 scored), 180 min, 750/1000, USD 300; SAP-C03 from 17 Nov 2026.

## Design
- Existing URL stays the course home (Overview). New course tabs under `certifications/<slug>/<tab>/`.
- Shared material (services, comparisons, decoder, patterns, cheat sheets, tools) lives once under `certifications/aws-architect/…`
  and both courses' tab bars link to it (no duplicate pages).
- Content in `tools/awscert/` (text formats in `tools/awslib.py`); builder `tools/build_awscert.py`; browser code `assets/aws.js`, `assets/aws.css`.
- Practice questions join the quiz bank (tech `aws`, certs label) → quiz centre and course quizzes; full mocks are separate files,
  never in practice.
- Service registry `services.txt` = single source for service links (existing card anchor or new service guide page).

## Phases
- [x] 1a Audit, official syllabus captured
- [x] 1b Framework: parser, builder, tab bar, shared pages, registry, coverage matrix, cert page integration
      (Overview / Study Plan / Quizzes rendered in the Python-page frame; old #plan/#practice hashes redirect; quiz modes,
      Choose-N, flag for review; scenario practice; mock engine; planner; My Progress; 7 tools; UI test aws_ui.mjs 61/61)
- [x] 2 Associate lessons (all 14 tasks): 14 pages, 68 topics, every doc link checked (soft-404 aware)
- [x] 3 Professional lessons (all 20 tasks / 115 skills): 21 pages, 84 topics incl. 6 case studies; 0 uncovered skills
- [x] 4 Service registry + new service guides + cross-links
- [x] 5 Practice/scenario questions (SAA ≥100 scenarios, SAP ≥120; totals with mocks SAA 350, SAP 400)
- [x] 6 Mock exams: 3 × 65 (130 min) SAA, 3 × 75 (180 min) SAP, no overlap
- [x] 7 Cheat sheets, comparisons, decoder, patterns (35), labs (30 + 20), tools (7)
- [ ] 8 Study planner, My Progress, readiness, tests, link/SEO checks, report

## Counts (update as built)
| Item | Target | Done |
|---|---|---|
| SAA lessons (topics) | all tasks | 14 (68), 14/14 tasks |
| SAP lessons (topics) | all skills | 21 (84), 115/115 skills |
| SAA practice questions | ≥155 (incl. ≥100 scenarios) | 157 (155 new + 2 earlier), 156 scenarios, 10 multi (+20 legacy set kept) |
| SAP practice questions | ≥175 (incl. ≥120 scenarios) | 176 (175 new + 1 earlier), 176 scenarios (+20 legacy set kept) |
| SAA mock questions | 195 | 195 (3 × 65, 20/17/15/13 by domain, 5 multi each); unique total 352 |
| SAP mock questions | 225 | 225 (3 × 75, 19/19/11/11/15 by domain, 5 multi each); unique total 401 |
| Patterns | 35 | 37 |
| Labs | 30 SAA + 20 SAP | 33 + 22 |
| Comparisons | ≥36 | 44 |
| Decoder entries | 20 | 20 |
| Cheat sheets | 28 + 6 special | 34 |
| Service registry | 16 categories | 131 services |
| Tools | 7 | 7 (engine; challenge draws from patterns + decoder) |


Answer positions of single-answer questions are spread by `rebalance_answers.py` (idempotent; run after adding questions).
