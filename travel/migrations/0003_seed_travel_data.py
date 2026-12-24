from django.db import migrations


REGIONS = [
    ('Issyk-Kul', 'Ысык-Көл', 12),
    ('Naryn', 'Нарын', 8),
    ('Osh', 'Ош', 7),
    ('Chuy', 'Чүй', 6),
    ('Talas', 'Талас', 5),
    ('Batken', 'Баткен', 4),
    ('Jalal-Abad', 'Жалал-Абад', 5),
]

DESTINATIONS = [
    ('Jeti-Oguz', 'Issyk-Kul', 'Горы,Трекинг', '2300', '42.30° N, 78.23° E'),
    ('Son-Kul', 'Naryn', 'Юрты,Озеро', '3016', '41.83° N, 75.16° E'),
    ('Karakol', 'Issyk-Kul', 'Город,Культура', '1770', '42.49° N, 78.39° E'),
]

TOURS = [
    ('К вершинам Ала-Тоо', 'Naryn', '7 дней', 'Средняя', '890.00', '4.9', 126, 'Треккинг,Горы'),
    ('Иссык-Куль: три берега', 'Issyk-Kul', '5 дней', 'Легкая', '620.00', '4.8', 94, 'Озёра,Автотур'),
    ('Конная степь Сон-Куля', 'Naryn', '4 дня', 'Средняя', '480.00', '4.9', 78, 'Конный,Юрты'),
    ('Культурный Бишкек и Чуй', 'Chuy', '3 дня', 'Легкая', '340.00', '4.7', 61, 'Культура,Город'),
    ('Тропа джайлоо', 'Jalal-Abad', '6 дней', 'Средняя', '760.00', '4.8', 52, 'Треккинг,Джайлоо'),
    ('Дикая Таласская долина', 'Talas', '5 дней', 'Средняя', '570.00', '4.6', 43, 'Конный,Природа'),
]


def seed_data(apps, schema_editor):
    Region = apps.get_model('travel', 'Region')
    Destination = apps.get_model('travel', 'Destination')
    Tour = apps.get_model('travel', 'Tour')

    regions = {}
    for name, name_ky, location_count in REGIONS:
        region, _ = Region.objects.update_or_create(
            name=name,
            defaults={'name_ky': name_ky, 'location_count': location_count},
        )
        regions[name] = region

    for name, region_name, tags, elevation, coordinates in DESTINATIONS:
        Destination.objects.update_or_create(
            name=name,
            defaults={
                'region': regions[region_name],
                'tags': tags,
                'elevation': elevation,
                'coordinates': coordinates,
            },
        )

    for name, region_name, duration, difficulty, price, rating, review_count, tags in TOURS:
        Tour.objects.update_or_create(
            name=name,
            defaults={
                'region': regions[region_name],
                'duration': duration,
                'difficulty': difficulty,
                'price': price,
                'rating': rating,
                'review_count': review_count,
                'tags': tags,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ('travel', '0002_alter_booking_options_alter_destination_options_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_data, migrations.RunPython.noop),
    ]
