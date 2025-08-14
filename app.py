from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
db = SQLAlchemy(app)

# Define the User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'user' or 'farmer'

# Define the Item model
class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)  # Added description field
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    image_url = db.Column(db.String(150))  # Added to store the image URL
    total_stock = db.Column(db.Float, nullable=False, default=0.0)  # New field for total stock

# Define the Cart model
class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)  # Updated to Float for decimal values

# Define the UserProfile model
class UserProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)

# Define the Order model
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

# Create database tables
with app.app_context():
    db.drop_all()  # Drop all tables
    db.create_all()  # Recreate all tables

# Define your routes here
@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_password, role=role)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(username=username, role=role).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['role'] = role
            return redirect(url_for('home'))
        else:
            flash('Invalid username, password, or role', 'danger')

    return render_template('login.html')

@app.route('/home')
def home():
    role = session.get('role')
    if role == 'farmer':
        return redirect(url_for('farmer_dashboard'))
    elif role == 'user':
        return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))

@app.route('/farmer_dashboard', methods=['GET', 'POST'])
def farmer_dashboard():
    if 'user_id' not in session or session['role'] != 'farmer':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        item_name = request.form.get('item_name')
        item_price = request.form.get('item_price')
        item_description = request.form.get('item_description')
        item_image = request.files.get('item_image')
        total_stock = request.form.get('total_stock')  # Get total stock from form
        
        if item_image:
            filename = secure_filename(item_image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            item_image.save(image_path)
            image_url = url_for('static', filename=f'uploads/{filename}')
        else:
            image_url = None
        
        new_item = Item(
            name=item_name, 
            price=float(item_price), 
            description=item_description, 
            farmer_id=session['user_id'], 
            image_url=image_url,
            total_stock=float(total_stock)  # Save total stock
        )
        db.session.add(new_item)
        db.session.commit()
        flash('Item added successfully!', 'success')
    
    items = Item.query.filter_by(farmer_id=session['user_id']).all()
    return render_template('farmer_dashboard.html', items=items)

@app.route('/update_item/<int:item_id>', methods=['GET', 'POST'])
def update_item(item_id):
    item = Item.query.get_or_404(item_id)
    if 'user_id' not in session or session['role'] != 'farmer' or item.farmer_id != session['user_id']:
        return redirect(url_for('login'))

    if request.method == 'POST':
        item.name = request.form.get('item_name')
        item.price = float(request.form.get('item_price'))
        item.description = request.form.get('item_description')  # Update description
        item.total_stock = float(request.form.get('total_stock'))  # Update stock
        item_image = request.files.get('item_image')
        
        if item_image:
            filename = secure_filename(item_image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            item_image.save(image_path)
            item.image_url = url_for('static', filename=f'uploads/{filename}')
        
        db.session.commit()
        flash('Item updated successfully!', 'success')
        return redirect(url_for('farmer_dashboard'))
    
    return render_template('update_item.html', item=item)

@app.route('/user_dashboard', methods=['GET', 'POST'])
def user_dashboard():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect(url_for('login'))

    if request.method == 'POST':
        item_id = request.form.get('item_id')
        quantity = request.form.get('quantity')
        
        new_cart_item = Cart(user_id=session['user_id'], item_id=item_id, quantity=float(quantity))
        db.session.add(new_cart_item)
        db.session.commit()
        flash('Item added to cart!', 'success')
    
    items = Item.query.all()
    
    # Fetch user's cart items
    cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
    cart_items_details = [(Item.query.get(cart_item.item_id), cart_item.quantity) for cart_item in cart_items]
    
    # Calculate total cart amount
    total_cart_amount = sum(item.price * quantity for item, quantity in cart_items_details)
    
    # Fetch user's orders
    orders = Order.query.filter_by(user_id=session['user_id']).all()
    order_details = [(Item.query.get(order.item_id), order.quantity, order.total_amount, order.order_date) for order in orders]

    return render_template('user_dashboard.html', items=items, cart_items_details=cart_items_details, total_cart_amount=total_cart_amount, order_details=order_details)

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
    items = [Item.query.get(cart_item.item_id) for cart_item in cart_items]
    
    # Calculate total cart amount
    total_cart_amount = sum(item.price * cart_item.quantity for item in items for cart_item in cart_items if cart_item.item_id == item.id)

    return render_template('cart.html', cart_items=cart_items, items=items, total_cart_amount=total_cart_amount)

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        address = request.form.get('address')
        contact_number = request.form.get('contact_number')
        payment_method = request.form.get('payment_method')
        
        # Create or update user profile
        user_profile = UserProfile.query.filter_by(user_id=session['user_id']).first()
        if not user_profile:
            user_profile = UserProfile(user_id=session['user_id'], name=name, address=address, contact_number=contact_number, payment_method=payment_method)
            db.session.add(user_profile)
        else:
            user_profile.name = name
            user_profile.address = address
            user_profile.contact_number = contact_number
            user_profile.payment_method = payment_method
        db.session.commit()

        # Get cart items before clearing
        cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
        items = [Item.query.get(cart_item.item_id) for cart_item in cart_items]
        
        # Create orders
        for item in items:
            quantity = next(cart_item.quantity for cart_item in cart_items if cart_item.item_id == item.id)
            total_amount = item.price * quantity
            order = Order(user_id=session['user_id'], item_id=item.id, quantity=quantity, total_amount=total_amount)
            db.session.add(order)
            
            # Update item stock
            item.total_stock -= quantity
        
        # Clear the cart
        Cart.query.filter_by(user_id=session['user_id']).delete()
        db.session.commit()
        
        flash('Order placed successfully!', 'success')
        return redirect(url_for('user_dashboard'))
    
    return render_template('checkout.html')

@app.route('/item_detail/<int:item_id>')
def item_detail(item_id):
    item = Item.query.get_or_404(item_id)
    return render_template('item_detail.html', item=item)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('role', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
