from flask import Flask, jsonify, request
from dotenv import load_dotenv
import os
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import User, db, Ads

load_dotenv()

app = Flask('my_app')
app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{os.getenv('USER_DB')}:{os.getenv('PASSWORD_DB')}@localhost:5432/{os.getenv('NAME_DB')}'
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print('БД создана')

@app.cli.command("del-db")
def del_all():
    db.drop_all()
    print('БД удалена')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
@app.route('/home')
def main_page():
    ads = Ads.query.order_by(Ads.date.desc()).all()
    ads_data = []
    for ad in ads:
        ads_data.append({
            'id': ad.id,
            'title': ad.title,
            'description': ad.description,
            'date': ad.date.isoformat(),
            'updated_at':ad.date.isoformat(),
            'author': {
                'id': ad.author.id,
                'first_name': ad.author.first_name,
                'last_name': ad.author.last_name,
                'email': ad.author.email
            }
        })
    return jsonify({
        'status': 'success',
        'count': len(ads_data),
        'ads': ads_data
    })


@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json()
    required_fields = ['first_name', 'last_name', 'email', 'password']

    for field in required_fields:
        if not data.get(field):
            return jsonify({
                'status': 'error',
                'message': f'{field} is required'
            }), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({
            'status': 'error',
            'message': 'User with this email already exists'
        }), 409

    user = User(
        first_name=data['first_name'],
        last_name=data['last_name'],
        email=data['email']
    )
    user.set_password(data['password'])

    db.session.add(user)
    db.session.commit()

    return jsonify({
        'status': 'success',
        'message': 'User registered successfully',
        'user': {
            'id': user.id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email
        }
    }), 201

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({
            'status': 'error',
            'message': 'Email and password are required'
        }), 400

    user = User.query.filter_by(email=data['email']).first()
    if user and user.check_password(data['password']):
        login_user(user)
        return jsonify({
            'status': 'success',
            'message': 'Login successful',
            'user': {
                'id': user.id,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email
            }
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Invalid email or password'
        }), 401

@app.route('/api/logout', methods=['POST'])
@login_required
def api_logout():
    logout_user()
    return jsonify({
        'status': 'success',
        'message': 'Logout successful'
    })


@app.route('/api/ads', methods=['POST'])
@login_required
def api_create_ad():
    data = request.get_json()
    if not data or not data.get('title') or not data.get('description'):
        return jsonify({
            'status': 'error',
            'message': 'Title and description are required'
        }), 400

    ad = Ads(
        title=data['title'],
        description=data['description'],
        author=current_user
    )

    db.session.add(ad)
    db.session.commit()

    return jsonify({
        'status': 'success',
        'message': 'Ad created successfully',
        'ad': {
            'id': ad.id,
            'title': ad.title,
            'description': ad.description,
            'date': ad.date.isoformat()
        }
    }), 201


@app.route('/api/ads/<int:ad_id>', methods=['GET'])
def api_get_ad(ad_id):
    ad = Ads.query.get_or_404(ad_id)
    return jsonify({
        'status': 'success',
        'ad': {
            'id': ad.id,
            'title': ad.title,
            'description': ad.description,
            'date': ad.date.isoformat(),
            'author': {
                'id': ad.author.id,
                'first_name': ad.author.first_name,
                'last_name': ad.author.last_name,
                'email': ad.author.email
            }
        }
    })

@app.route('/api/ads/<int:ad_id>', methods=['PUT'])
@login_required
def api_update_ad(ad_id):
    ad = Ads.query.get_or_404(ad_id)
    if ad.author != current_user:
        return jsonify({
            'status': 'error',
            'message': 'You can only edit your own ads'
        }), 403

    data = request.get_json()
    if 'title' in data:
        ad.title = data['title']
    if 'description' in data:
        ad.description = data['description']

    db.session.commit()
    return jsonify({
        'status': 'success',
        'message': 'Ad updated successfully',
        'ad': {
            'id': ad.id,
            'title': ad.title,
            'description': ad.description,
            'date': ad.date.isoformat()
        }
    })

@app.route('/api/ads/<int:ad_id>', methods=['DELETE'])
@login_required
def api_delete_ad(ad_id):
    ad = Ads.query.get_or_404(ad_id)
    if ad.author != current_user:
        return jsonify({
            'status': 'error',
            'message': 'You can only delete your own ads'
        }), 403
    db.session.delete(ad)
    db.session.commit()

    return jsonify({
        'status': 'success',
        'message': 'Ad deleted successfully'
    })

if __name__ == '__main__':
    app.run(debug=True)
