from app.config.settings import settings
def batch_limits():
    return {"pickup_radius":settings.batch_pickup_radius_km,"drop_radius":settings.batch_drop_radius_km,"max_extra":settings.batch_max_extra_km,"min_saving":settings.batch_min_saving_km}
