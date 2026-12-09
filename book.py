from product import Product

class Book(Product):
    def __init__(self, name, price, author):
        super().__init__(name, price)
        self.author = author
        
    def display_info(self):
        return f"{super().display_info()} | Author: {self.author}"

   

