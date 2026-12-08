# Changelog

<!-- pyml disable md024 -->

All notable changes to this project will be documented in this file.

The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `family_of()` and `in_family()`: the families of one licence by trove
  classifier (`BSD-3-Clause` is in `BSD License`); the members are on the
  lists page ([#323])
- The database and the compact bundle keep the text of each licence
  exception; a database of an older build is `build v11 outdated` until
  `licenseid update` ([#325])

### Changed

- **Behaviour change:** a GNU notice answers the version it grants: a text of
  another GNU licence (`GPL-1.0-only` for a notice of version 2 or later) is
  no answer, and a notice wrapped in comment marks is read ([#317])
- **Behaviour change:** a GNU notice that grants one version without "or
  later" (the List's `GPL-3.0-only` header) answers its ID at 0.855 or more, where
  it gave no answer ([#319])
- **Behaviour change:** an input that is a Mozilla Public License notice alone
  answers its licence (Exhibit B: `MPL-2.0-no-copyleft-exception`); an MPL
  notice beside another licence's notice or text gives no answer ([#320])
- **Behaviour change:** a short value that is one GNU notice and nothing else
  answers its grant (`Licensed under the GNU Lesser General Public License
  v2.1`: `LGPL-2.1-only`), where it gave none ([#322])

[#3]: https://github.com/bact/licenseid/pull/3
[#4]: https://github.com/bact/licenseid/pull/4
[#5]: https://github.com/bact/licenseid/pull/5
[#8]: https://github.com/bact/licenseid/pull/8
[#10]: https://github.com/bact/licenseid/pull/10
[#11]: https://github.com/bact/licenseid/pull/11
[#12]: https://github.com/bact/licenseid/pull/12
[#16]: https://github.com/bact/licenseid/pull/16
[#19]: https://github.com/bact/licenseid/pull/19
[#21]: https://github.com/bact/licenseid/pull/21
[#22]: https://github.com/bact/licenseid/pull/22
[#24]: https://github.com/bact/licenseid/pull/24
[#25]: https://github.com/bact/licenseid/pull/25
[#28]: https://github.com/bact/licenseid/pull/28
[#31]: https://github.com/bact/licenseid/pull/31
[#32]: https://github.com/bact/licenseid/pull/32
[#33]: https://github.com/bact/licenseid/pull/33
[#34]: https://github.com/bact/licenseid/pull/34
[#36]: https://github.com/bact/licenseid/pull/36
[#37]: https://github.com/bact/licenseid/pull/37
[#39]: https://github.com/bact/licenseid/pull/39
[#46]: https://github.com/bact/licenseid/pull/46
[#50]: https://github.com/bact/licenseid/pull/50
[#51]: https://github.com/bact/licenseid/pull/51
[#53]: https://github.com/bact/licenseid/pull/53
[#54]: https://github.com/bact/licenseid/pull/54
[#55]: https://github.com/bact/licenseid/pull/55
[#56]: https://github.com/bact/licenseid/pull/56
[#57]: https://github.com/bact/licenseid/pull/57
[#58]: https://github.com/bact/licenseid/pull/58
[#59]: https://github.com/bact/licenseid/pull/59
[#60]: https://github.com/bact/licenseid/pull/60
[#61]: https://github.com/bact/licenseid/pull/61
[#62]: https://github.com/bact/licenseid/pull/62
[#65]: https://github.com/bact/licenseid/pull/65
[#66]: https://github.com/bact/licenseid/pull/66
[#67]: https://github.com/bact/licenseid/pull/67
[#68]: https://github.com/bact/licenseid/pull/68
[#69]: https://github.com/bact/licenseid/pull/69
[#70]: https://github.com/bact/licenseid/pull/70
[#72]: https://github.com/bact/licenseid/pull/72
[#73]: https://github.com/bact/licenseid/pull/73
[#74]: https://github.com/bact/licenseid/pull/74
[#76]: https://github.com/bact/licenseid/pull/76
[#77]: https://github.com/bact/licenseid/pull/77
[#80]: https://github.com/bact/licenseid/pull/80
[#82]: https://github.com/bact/licenseid/pull/82
[#85]: https://github.com/bact/licenseid/pull/85
[#86]: https://github.com/bact/licenseid/pull/86
[#90]: https://github.com/bact/licenseid/pull/90
[#94]: https://github.com/bact/licenseid/pull/94
[#95]: https://github.com/bact/licenseid/pull/95
[#96]: https://github.com/bact/licenseid/pull/96
[#97]: https://github.com/bact/licenseid/pull/97
[#99]: https://github.com/bact/licenseid/pull/99
[#101]: https://github.com/bact/licenseid/pull/101
[#117]: https://github.com/bact/licenseid/pull/117
[#119]: https://github.com/bact/licenseid/pull/119
[#120]: https://github.com/bact/licenseid/pull/120
[#121]: https://github.com/bact/licenseid/pull/121
[#122]: https://github.com/bact/licenseid/pull/122
[#125]: https://github.com/bact/licenseid/pull/125
[#126]: https://github.com/bact/licenseid/pull/126
[#128]: https://github.com/bact/licenseid/pull/128
[#130]: https://github.com/bact/licenseid/pull/130
[#131]: https://github.com/bact/licenseid/pull/131
[#132]: https://github.com/bact/licenseid/pull/132
[#134]: https://github.com/bact/licenseid/pull/134
[#135]: https://github.com/bact/licenseid/pull/135
[#138]: https://github.com/bact/licenseid/pull/138
[#139]: https://github.com/bact/licenseid/pull/139
[#141]: https://github.com/bact/licenseid/pull/141
[#144]: https://github.com/bact/licenseid/pull/144
[#145]: https://github.com/bact/licenseid/pull/145
[#146]: https://github.com/bact/licenseid/pull/146
[#147]: https://github.com/bact/licenseid/pull/147
[#148]: https://github.com/bact/licenseid/pull/148
[#149]: https://github.com/bact/licenseid/pull/149
[#151]: https://github.com/bact/licenseid/pull/151
[#152]: https://github.com/bact/licenseid/pull/152
[#157]: https://github.com/bact/licenseid/pull/157
[#158]: https://github.com/bact/licenseid/pull/158
[#161]: https://github.com/bact/licenseid/pull/161
[#162]: https://github.com/bact/licenseid/pull/162
[#163]: https://github.com/bact/licenseid/pull/163
[#165]: https://github.com/bact/licenseid/pull/165
[#167]: https://github.com/bact/licenseid/pull/167
[#168]: https://github.com/bact/licenseid/pull/168
[#170]: https://github.com/bact/licenseid/pull/170
[#171]: https://github.com/bact/licenseid/pull/171
[#172]: https://github.com/bact/licenseid/pull/172
[#177]: https://github.com/bact/licenseid/pull/177
[#181]: https://github.com/bact/licenseid/pull/181
[#183]: https://github.com/bact/licenseid/pull/183
[#184]: https://github.com/bact/licenseid/pull/184
[#186]: https://github.com/bact/licenseid/pull/186
[#188]: https://github.com/bact/licenseid/pull/188
[#190]: https://github.com/bact/licenseid/pull/190
[#191]: https://github.com/bact/licenseid/pull/191
[#194]: https://github.com/bact/licenseid/pull/194
[#195]: https://github.com/bact/licenseid/pull/195
[#197]: https://github.com/bact/licenseid/pull/197
[#207]: https://github.com/bact/licenseid/pull/207
[#208]: https://github.com/bact/licenseid/pull/208
[#209]: https://github.com/bact/licenseid/pull/209
[#210]: https://github.com/bact/licenseid/pull/210
[#211]: https://github.com/bact/licenseid/pull/211
[#212]: https://github.com/bact/licenseid/pull/212
[#214]: https://github.com/bact/licenseid/pull/214
[#216]: https://github.com/bact/licenseid/pull/216
[#217]: https://github.com/bact/licenseid/pull/217
[#219]: https://github.com/bact/licenseid/pull/219
[#220]: https://github.com/bact/licenseid/pull/220
[#221]: https://github.com/bact/licenseid/pull/221
[#222]: https://github.com/bact/licenseid/pull/222
[#224]: https://github.com/bact/licenseid/pull/224
[#225]: https://github.com/bact/licenseid/pull/225
[#226]: https://github.com/bact/licenseid/pull/226
[#227]: https://github.com/bact/licenseid/pull/227
[#228]: https://github.com/bact/licenseid/pull/228
[#229]: https://github.com/bact/licenseid/pull/229
[#231]: https://github.com/bact/licenseid/pull/231
[#232]: https://github.com/bact/licenseid/pull/232
[#233]: https://github.com/bact/licenseid/pull/233
[#234]: https://github.com/bact/licenseid/pull/234
[#235]: https://github.com/bact/licenseid/pull/235
[#238]: https://github.com/bact/licenseid/pull/238
[#239]: https://github.com/bact/licenseid/pull/239
[#241]: https://github.com/bact/licenseid/pull/241
[#242]: https://github.com/bact/licenseid/pull/242
[#243]: https://github.com/bact/licenseid/pull/243
[#246]: https://github.com/bact/licenseid/pull/246
[#247]: https://github.com/bact/licenseid/pull/247
[#249]: https://github.com/bact/licenseid/pull/249
[#256]: https://github.com/bact/licenseid/pull/256
[#257]: https://github.com/bact/licenseid/pull/257
[#262]: https://github.com/bact/licenseid/pull/262
[#282]: https://github.com/bact/licenseid/pull/282
[#284]: https://github.com/bact/licenseid/pull/284
[#286]: https://github.com/bact/licenseid/pull/286
[#287]: https://github.com/bact/licenseid/pull/287
[#290]: https://github.com/bact/licenseid/pull/290
[#294]: https://github.com/bact/licenseid/pull/294
[#296]: https://github.com/bact/licenseid/pull/296
[#302]: https://github.com/bact/licenseid/pull/302
[#305]: https://github.com/bact/licenseid/pull/305
[#306]: https://github.com/bact/licenseid/pull/306
[#317]: https://github.com/bact/licenseid/pull/317
[#319]: https://github.com/bact/licenseid/pull/319
[#320]: https://github.com/bact/licenseid/pull/320
[#322]: https://github.com/bact/licenseid/pull/322
[#323]: https://github.com/bact/licenseid/pull/323
[#325]: https://github.com/bact/licenseid/pull/325

[0.10.1]: https://github.com/bact/licenseid/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/bact/licenseid/compare/v0.9.4...v0.10.0
[0.9.4]: https://github.com/bact/licenseid/compare/v0.9.3...v0.9.4
[0.9.3]: https://github.com/bact/licenseid/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/bact/licenseid/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/bact/licenseid/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/bact/licenseid/compare/v0.8.4...v0.9.0
[0.8.4]: https://github.com/bact/licenseid/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/bact/licenseid/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/bact/licenseid/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/bact/licenseid/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/bact/licenseid/compare/v0.7.3...v0.8.0
[0.7.3]: https://github.com/bact/licenseid/compare/v0.7.2...v0.7.3
[0.7.2]: https://github.com/bact/licenseid/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/bact/licenseid/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/bact/licenseid/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/bact/licenseid/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/bact/licenseid/compare/v0.4.3...v0.5.0
[0.4.3]: https://github.com/bact/licenseid/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/bact/licenseid/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/bact/licenseid/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/bact/licenseid/compare/v0.3.7...v0.4.0
[0.3.7]: https://github.com/bact/licenseid/compare/v0.3.6...v0.3.7
[0.3.6]: https://github.com/bact/licenseid/compare/v0.3.5...v0.3.6
[0.3.5]: https://github.com/bact/licenseid/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/bact/licenseid/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/bact/licenseid/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/bact/licenseid/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/bact/licenseid/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/bact/licenseid/compare/v0.2.3...v0.3.0
[0.2.3]: https://github.com/bact/licenseid/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/bact/licenseid/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/bact/licenseid/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/bact/licenseid/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/bact/licenseid/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/bact/licenseid/releases/tag/v0.1.0
