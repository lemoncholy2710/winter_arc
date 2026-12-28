### A. Same settings, only smoothing changes (threshold 0.0, min-chapter 75)

Cells are precision / recall / F1.

| smooth | gcd | timing | trees | average F1 |
|---|---|---|---|---|
| 1 (none) | 62% / 56% / 59% (5 of 8 detections right) | 58% / 88% / 70% (7 of 12 detections right) | 75% / 75% / 75% (9 of 12 detections right) | 68% |
| 2 | 56% / 56% / 56% (5 of 9 detections right) | 45% / 62% / 53% (5 of 11 detections right) | 82% / 75% / 78% (9 of 11 detections right) | 62% |
| 3 (final) | 100% / 56% / 71% (5 of 5 detections right) | 60% / 75% / 67% (6 of 10 detections right) | 89% / 67% / 76% (8 of 9 detections right) | 71% |
| 4 | 100% / 44% / 62% (4 of 4 detections right) | 67% / 75% / 71% (6 of 9 detections right) | 88% / 58% / 70% (7 of 8 detections right) | 67% |

### B. Each smoothing value with its own best threshold (chosen on trees and gcd only)

| smooth (threshold) | gcd | timing | trees | average F1 |
|---|---|---|---|---|
| 1 (none) (-0.25) | 67% / 67% / 67% (6 of 9 detections right) | 54% / 88% / 67% (7 of 13 detections right) | 71% / 83% / 77% (10 of 14 detections right) | 70% |
| 2 (0.25) | 80% / 44% / 57% (4 of 5 detections right) | 62% / 62% / 62% (5 of 8 detections right) | 100% / 67% / 80% (8 of 8 detections right) | 67% |
| 3 (0.0) | 100% / 56% / 71% (5 of 5 detections right) | 60% / 75% / 67% (6 of 10 detections right) | 89% / 67% / 76% (8 of 9 detections right) | 71% |
| 4 (-0.25) | 86% / 67% / 75% (6 of 7 detections right) | 60% / 75% / 67% (6 of 10 detections right) | 89% / 67% / 76% (8 of 9 detections right) | 73% |
