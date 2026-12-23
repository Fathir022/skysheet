export type Difficulty = 'Beginner' | 'Intermediate' | 'Advanced';

export interface SheetFile {
  path: string;
  size: string;
}

export interface SheetItem {
  id: string;
  title: string;
  composer: string;
  instrument: string;
  difficulty: Difficulty;
  keySignature: string;
  bpm: number;
  files: {
    pdf?: SheetFile;
    json?: SheetFile;
    txt?: SheetFile;
  };
}

export const SHEETS: SheetItem[] = [
  {
    id: 'komm-susser-tod-wip3',
    title: 'Komm, Süsser Tod (WIP 3)',
    composer: 'Shiro Sagisu · Arr. Fathir_Gimank',
    instrument: 'Sky Instrument',
    difficulty: 'Advanced',
    keySignature: 'C Major',
    bpm: 600,
    files: {
      txt: {
        path: '/sheets/Komm_Susser_Tod_WIP3.txt',
        size: '2.4 KB',
      },
    },
  },
  {
    id: 'mrs-magic-rev',
    title: 'Mrs. Magic (Rev)',
    composer: 'Strawberry Guy · Arr. Fathir_Gimank',
    instrument: 'Sky Instrument',
    difficulty: 'Intermediate',
    keySignature: 'C Major',
    bpm: 528,
    files: {
      txt: {
        path: '/sheets/Mrs_Magic_Rev.txt',
        size: '2.0 KB',
      },
    },
  },
  {
    id: 'you-are-my-irreplaceable-treasure',
    title: 'You Are My Irreplaceable Treasure (m64-78)',
    composer: 'Laur · Arr. Fathir',
    instrument: 'Sky Instrument',
    difficulty: 'Advanced',
    keySignature: 'Bb Major',
    bpm: 572,
    files: {
      txt: {
        path: '/sheets/You_Are_My_Irreplaceable_Treasure_m64-78.txt',
        size: '1.6 KB',
      },
    },
  },
  {
    id: 'love-v2',
    title: 'love. (v.2)',
    composer: 'wave to earth · Arr. Fathir',
    instrument: 'Sky Instrument',
    difficulty: 'Intermediate',
    keySignature: 'C Major',
    bpm: 472,
    files: {
      pdf: {
        path: '/sheets/love.v.2.pdf',
        size: '93 KB',
      },
      txt: {
        path: '/sheets/love.v.2.txt',
        size: '1.7 KB',
      },
    },
  },
  {
    id: 'sample-piano-score',
    title: 'Sample Piano Score (Demo PDF & JSON)',
    composer: 'Sample Arranger',
    instrument: 'Piano',
    difficulty: 'Beginner',
    keySignature: 'C Major',
    bpm: 120,
    files: {
      pdf: {
        path: '/sheets/sample-piano-score.pdf',
        size: '0.5 KB',
      },
      json: {
        path: '/sheets/sample-piano-score.json',
        size: '0.1 KB',
      },
    },
  },
];
