from pathlib import Path
from django.conf import settings

TRACKS = {
    'MotorPark Romania': {
        'slug': 'motorpark-romania',
        'code': 'ROU',
        'turns': 14,
        'straight_m': 950,
        'vibe': 'Fast main straight & technical infield',
        'svg_path': 'M 25 82 L 155 82 C 178 82 182 55 160 50 L 122 45 C 108 42 115 24 95 24 L 62 28 C 46 30 52 52 38 56 C 20 60 14 82 25 82 Z',
    },
    'Transilvania Motor Ring': {
        'slug': 'transilvania-motor-ring',
        'code': 'ROU',
        'turns': 15,
        'straight_m': 700,
        'vibe': 'Elevation changes & blind crests',
        'svg_path': 'M 32 78 L 128 84 C 155 85 172 64 156 46 C 142 30 120 44 108 32 C 95 18 68 20 58 38 C 48 54 18 58 32 78 Z',
    },
    'Autodromo Internazionale del Mugello': {
        'slug': 'mugello',
        'code': 'ITA',
        'turns': 15,
        'straight_m': 1141,
        'vibe': 'High-speed sweepers & massive straight',
        'svg_path': 'M 22 84 L 164 80 C 182 78 180 56 160 54 L 136 52 C 122 50 132 26 110 24 C 88 22 86 44 68 42 C 52 40 48 26 32 34 C 16 42 12 84 22 84 Z',
    },
    'Brno Circuit': {
        'slug': 'brno',
        'code': 'CZE',
        'turns': 14,
        'straight_m': 636,
        'vibe': 'Wide flowing corners & uphill finish',
        'svg_path': 'M 26 70 C 30 35 68 20 105 26 C 138 32 174 28 176 52 C 178 76 142 86 116 74 C 96 64 86 86 58 84 C 36 82 24 80 26 70 Z',
    },
    'Red Bull Ring': {
        'slug': 'red-bull-ring',
        'code': 'AUT',
        'turns': 11,
        'straight_m': 626,
        'vibe': 'Heavy braking zones & Alpine elevation',
        'svg_path': 'M 26 82 L 154 84 L 172 52 L 104 22 L 88 46 L 44 48 L 26 82 Z',
    },
    'Autodromo Nazionale Monza': {
        'slug': 'monza',
        'code': 'ITA',
        'turns': 11,
        'straight_m': 1120,
        'vibe': 'Temple of Speed & slipstream battles',
        'svg_path': 'M 28 84 L 162 84 C 182 84 182 58 158 58 L 118 58 L 96 24 L 62 26 L 48 56 L 28 84 Z',
    },
    'Autodromo do Estoril': {
        'slug': 'estoril',
        'code': 'POR',
        'turns': 13,
        'straight_m': 986,
        'vibe': 'Technical chicane & windy coastal tarmac',
        'svg_path': 'M 24 82 L 160 82 C 178 80 176 54 152 54 L 126 56 L 114 26 L 74 28 L 68 54 L 40 48 L 24 82 Z',
    },
    'Lusail International Circuit': {
        'slug': 'lusail',
        'code': 'QAT',
        'turns': 16,
        'straight_m': 1068,
        'vibe': 'Floodlit desert speed & medium-speed flow',
        'svg_path': 'M 22 82 L 168 82 C 180 80 178 60 162 56 L 138 52 C 148 34 124 22 104 34 L 84 26 C 60 22 52 46 38 50 C 20 56 14 82 22 82 Z',
    },
    'Circuit de Spa-Francorchamps': {
        'slug': 'spa-francorchamps',
        'code': 'BEL',
        'turns': 19,
        'straight_m': 770,
        'vibe': 'Eau Rouge, Raidillon & unpredictable weather',
        'svg_path': 'M 22 82 L 54 62 L 118 22 C 154 18 182 40 168 62 C 156 80 120 70 94 74 L 42 86 L 22 82 Z',
    },
    'Algarve International Circuit': {
        'slug': 'portimao',
        'code': 'POR',
        'turns': 15,
        'straight_m': 969,
        'vibe': 'Rollercoaster drops & steep crests',
        'svg_path': 'M 22 82 L 154 82 C 176 80 178 52 152 46 L 128 42 C 118 22 84 20 76 42 L 54 34 C 32 32 16 62 22 82 Z',
    },
    'Circuito de Jerez - Angel Nieto': {
        'slug': 'jerez',
        'code': 'ESP',
        'turns': 13,
        'straight_m': 607,
        'vibe': 'Late braking hairpins & fast right-handers',
        'svg_path': 'M 28 78 L 118 82 C 148 84 176 66 170 42 C 164 22 128 24 114 40 L 82 32 C 56 26 24 44 28 78 Z',
    },
    'Misano World Circuit Marco Simoncelli': {
        'slug': 'misano',
        'code': 'ITA',
        'turns': 16,
        'straight_m': 530,
        'vibe': 'Flat, aggressive curb-riding & Curvone',
        'svg_path': 'M 26 78 L 106 82 L 126 62 L 166 64 C 180 62 178 34 156 30 L 96 24 L 68 48 L 36 46 L 26 78 Z',
    },
    'MotorLand Aragon': {
        'slug': 'motorland-aragon',
        'code': 'ESP',
        'turns': 17,
        'straight_m': 968,
        'vibe': 'Corkscrew descent, long back straight & MotoStudent home',
        'svg_path': 'M 22 76 L 158 76 C 178 76 180 48 156 44 L 120 42 L 98 22 L 62 26 L 74 48 L 38 50 C 20 52 14 76 22 76 Z',
    },
    'Autodromo Enzo e Dino Ferrari (Imola)': {
        'slug': 'imola',
        'code': 'ITA',
        'turns': 21,
        'straight_m': 530,
        'vibe': 'Old-school chicanes, Acque Minerali & anti-clockwise flow',
        'svg_path': 'M 20 74 L 64 62 L 96 68 L 146 34 C 168 22 182 42 162 56 L 118 82 L 58 84 L 20 74 Z',
    },
    'Autodromo Vallelunga Piero Taruffi': {
        'slug': 'vallelunga',
        'code': 'ITA',
        'turns': 14,
        'straight_m': 600,
        'vibe': 'High-speed Curvone & tight Roman infield hairpins',
        'svg_path': 'M 24 80 L 144 82 C 174 82 176 42 146 34 L 102 26 L 86 52 L 54 44 C 30 40 16 64 24 80 Z',
    },
    'Cremona Circuit': {
        'slug': 'cremona',
        'code': 'ITA',
        'turns': 13,
        'straight_m': 970,
        'vibe': 'WorldSBK stop-and-go layout with a huge back straight',
        'svg_path': 'M 24 82 L 166 82 C 180 80 176 52 152 50 L 118 48 L 108 26 L 64 28 L 54 54 L 24 62 Z',
    },
    'Autodromo Riccardo Paletti (Varano)': {
        'slug': 'varano',
        'code': 'ITA',
        'turns': 11,
        'straight_m': 510,
        'vibe': 'Compact technical Italian circuit in Motor Valley',
        'svg_path': 'M 30 78 L 142 78 C 166 78 168 48 144 42 L 92 34 C 60 30 34 46 30 78 Z',
    },
    'TT Circuit Assen': {
        'slug': 'assen',
        'code': 'NED',
        'turns': 18,
        'straight_m': 487,
        'vibe': 'Cathedral of Speed & relentless rapid direction changes',
        'svg_path': 'M 28 84 L 112 84 L 138 64 L 172 58 C 180 42 156 22 128 28 L 96 42 L 66 26 C 42 26 24 52 28 84 Z',
    },
    'Circuit de Barcelona-Catalunya': {
        'slug': 'barcelona-catalunya',
        'code': 'ESP',
        'turns': 14,
        'straight_m': 1047,
        'vibe': 'Long main straight & tire-punishing right-hand sweepers',
        'svg_path': 'M 22 82 L 166 82 C 180 80 176 54 154 50 L 128 46 L 112 24 L 68 28 L 78 52 L 36 56 Z',
    },
    'Sachsenring': {
        'slug': 'sachsenring',
        'code': 'GER',
        'turns': 13,
        'straight_m': 700,
        'vibe': 'Relentless left-handers & the Waterfall plunge',
        'svg_path': 'M 26 74 L 104 82 C 148 84 178 60 166 36 C 154 18 118 24 108 44 L 74 36 C 46 30 22 50 26 74 Z',
    },
    'Hungaroring': {
        'slug': 'hungaroring',
        'code': 'HUN',
        'turns': 14,
        'straight_m': 908,
        'vibe': 'Twisty valley circuit demanding crisp mid-corner rhythm',
        'svg_path': 'M 24 80 L 146 80 L 168 58 L 134 46 L 142 26 L 86 24 L 76 48 L 42 42 L 24 80 Z',
    },
    'Slovakia Ring': {
        'slug': 'slovakia-ring',
        'code': 'SVK',
        'turns': 14,
        'straight_m': 900,
        'vibe': 'Fast artificial crests & wide high-speed bends',
        'svg_path': 'M 20 80 L 164 80 C 180 78 178 50 156 48 L 116 48 L 96 24 L 54 28 L 44 54 L 20 62 Z',
    },
}

DEFAULT_TRACK = {
    'slug': 'default',
    'code': 'TRK',
    'turns': 12,
    'straight_m': 800,
    'vibe': 'Motorcycle racing circuit',
    'svg_path': 'M 26 80 L 154 80 C 176 80 176 46 150 42 L 96 28 C 60 22 24 48 26 80 Z',
}


def find_track_image(slug):
    img_dir = Path(settings.BASE_DIR) / 'static' / 'img' / 'circuits'
    exts = ('jpg', 'jpeg', 'png', 'webp', 'svg')
    for ext in exts:
        if (img_dir / f'{slug}.{ext}').exists():
            return f'img/circuits/{slug}.{ext}', False
    for ext in exts:
        if (img_dir / f'{slug}-logo.{ext}').exists():
            return f'img/circuits/{slug}-logo.{ext}', True
    return None, False


def get_track_meta(circuit_name):
    info = dict(TRACKS.get(circuit_name, DEFAULT_TRACK))
    path, is_logo = find_track_image(info['slug'])
    info['image_path'] = path
    info['is_logo'] = is_logo
    return info

 
