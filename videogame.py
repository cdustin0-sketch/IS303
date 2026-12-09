from product import Product

class VideoGame(Product):
    def __init__(self, name, price, platform):
        super().__init__(name, price)
        self.platform = platform

    def get_platform(self):
        return self.platform

    def set_platform(self, platform):
        self.platform = platform