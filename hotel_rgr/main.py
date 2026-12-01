from controller import AppController
from model import HotelModel
from view import ConsoleView

if __name__ == "__main__":
    AppController(HotelModel(), ConsoleView()).run()