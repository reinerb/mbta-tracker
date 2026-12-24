class Train:
    def __init__(self, scheduled: str, estimated: str | None, cancelled: bool):
        self.scheduled = scheduled
        self.estimated = estimated
        self.cancelled = cancelled

    @property
    def due(self) -> str:
        return self.estimated if self.estimated is not None else self.scheduled


def parse_trains(response: dict) -> list[Train]:
    trains = []

    predictions = {item["id"]: item for item in response.get("included", [])}

    for schedule in response["data"]:
        scheduled = schedule["attributes"]["arrival_time"]

        prediction_relationship = schedule["relationships"]["prediction"]["data"]

        if prediction_relationship is not None:
            prediction_id = prediction_relationship["id"]
            prediction = predictions[prediction_id]
            estimated = prediction["attributes"]["arrival_time"]
            cancelled = prediction["attributes"]["schedule_relationship"] in (
                "CANCELLED",
                "SKIPPED",
            )
        else:
            estimated = None
            cancelled = False

        trains.append(Train(scheduled, estimated, cancelled))

    return trains


def next_trains(trains: list[Train], now: str, limit: int = 3) -> list[Train]:
    upcoming_trains = [train for train in trains if train.due >= now]
    return sorted(upcoming_trains, key=lambda train: train.due)[:limit]
