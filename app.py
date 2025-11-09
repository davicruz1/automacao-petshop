import os
import secrets
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileSize
from wtforms import StringField, DateField, SelectField, BooleanField, TextAreaField, SubmitField, IntegerField, PasswordField
from wtforms.validators import DataRequired, Length, Optional
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv() # Carrega variáveis do .env

# --- Configuração ---
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'uma-chave-secreta-muito-dificil-de-adivinhar')
basedir = os.path.abspath(os.path.dirname(__file__))

# Configuração do Banco de Dados
DATABASE_URL = os.environ.get('DATABASE_URL')
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL or 'sqlite:///' + os.path.join(basedir, 'petshop.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configuração de Upload
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB

# --- Inicialização das Extensões ---
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# --- Modelos do Banco de Dados ---
class Cachorro(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    genero = db.Column(db.String(1), nullable=False) # 'M' ou 'F'
    proprietario = db.Column(db.String(100), nullable=False)
    
    classificacao = db.Column(db.String(50), default='')
    castrado = db.Column(db.Boolean, default=False)
    grau_energia = db.Column(db.String(1), nullable=False) # 'B', 'M', 'A'
    reativo_caes = db.Column(db.Boolean, default=False)
    reativo_pessoas = db.Column(db.Boolean, default=False)
    restricao_alimentos = db.Column(db.Text, default='')
    gosta_contato = db.Column(db.Boolean, default=True)
    responde_estimulos = db.Column(db.Boolean, default=True)

    # --- CAMPOS DO CRONOGRAMA ---
    freq_segunda = db.Column(db.Boolean, default=False)
    freq_terca = db.Column(db.Boolean, default=False)
    freq_quarta = db.Column(db.Boolean, default=False)
    freq_quinta = db.Column(db.Boolean, default=False)
    freq_sexta = db.Column(db.Boolean, default=False)
    freq_sabado = db.Column(db.Boolean, default=False)
    freq_domingo = db.Column(db.Boolean, default=False)
    duracao_passeio = db.Column(db.String(10), nullable=False, default='medio') # curto, medio, longo
    grupo_passeio = db.Column(db.String(10), nullable=False, default='pequeno') # pequeno, grande
    
    passeia_na_praca = db.Column(db.Boolean, default=False)
    enriquecimento_ambiental = db.Column(db.Boolean, default=False)
    
    # --- CAMPO MODIFICADO (de Boolean para Text) ---
    atividade_mental_descricao = db.Column(db.Text, default='')
    
    presencas = db.Column(db.Text, default='')
    foto_perfil = db.Column(db.String(100), nullable=False, default='default_pet.png')

    def __repr__(self):
        return f'<Cachorro {self.nome}>'

# --- Funções Auxiliares ---
def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(app.config['UPLOAD_FOLDER'], picture_fn)
    form_picture.save(picture_path)
    return picture_fn

# --- Formulários ---
class CachorroForm(FlaskForm):
    nome = StringField('Nome do pet', validators=[DataRequired(), Length(min=2, max=100)])
    data_nascimento = DateField('Data de Nascimento (AAAA-MM-DD)', format='%Y-%m-%d', validators=[DataRequired()])
    genero = SelectField('Gênero', choices=[('M', 'Macho'), ('F', 'Fêmea')], validators=[DataRequired()])
    proprietario = StringField('Nome do dono', validators=[DataRequired(), Length(min=2, max=100)])
    classificacao = StringField('Classificação (Ex: Porte Pequeno, Raça)', validators=[Optional(), Length(max=50)])
    castrado = BooleanField('Castrado')
    grau_energia = SelectField('Grau de Energia', choices=[('B', 'Baixo'), ('M', 'Médio'), ('A', 'Alto')], validators=[DataRequired()])
    reativo_caes = BooleanField('Reativo a cães')
    reativo_pessoas = BooleanField('Reativo a pessoas')
    restricao_alimentos = TextAreaField('Restrição de Alimentos (Opcional)')
    gosta_contato = BooleanField('Gosta de contato físico')
    responde_estimulos = BooleanField('Responde a estímulos (brinquedos, etc)')
    
    # --- CAMPOS DO CRONOGRAMA ---
    freq_segunda = BooleanField('Segunda')
    freq_terca = BooleanField('Terça')
    freq_quarta = BooleanField('Quarta')
    freq_quinta = BooleanField('Quinta')
    freq_sexta = BooleanField('Sexta')
    freq_sabado = BooleanField('Sábado')
    freq_domingo = BooleanField('Domingo')
    duracao_passeio = SelectField('Duração do Passeio', choices=[
        ('curto', 'Curto'),
        ('medio', 'Médio'),
        ('longo', 'Longo')
    ], validators=[DataRequired()])
    grupo_passeio = SelectField('Grupo do Passeio', choices=[
        ('pequeno', 'Pequeno'),
        ('grande', 'Grande')
    ], validators=[DataRequired()])
    
    passeia_na_praca = BooleanField('Passeia na praça')
    enriquecimento_ambiental = BooleanField('Faz enriquecimento ambiental')
    
    # --- CAMPO MODIFICADO (de BooleanField para TextAreaField) ---
    atividade_mental_descricao = TextAreaField('Atividade Mental (Opcional)')
    
    presencas = TextAreaField('Registro de Presenças (Ex: 20/10, 22/10...)')
    foto = FileField('Foto do Pet (Opcional, max 5MB)', validators=[
        FileAllowed(['jpg', 'png', 'jpeg'], 'Apenas imagens .jpg ou .png são permitidas!'),
        FileSize(max_size=app.config['MAX_CONTENT_LENGTH'], message='A foto deve ter no máximo 5MB.'),
        Optional()
    ])
    submit = SubmitField('Salvar')

# --- Rotas (Views) ---

@app.route('/')
def index():
    PER_PAGE = 10 
    query = request.args.get('pesquisa')
    page = request.args.get('page', 1, type=int)
    
    base_query = Cachorro.query
    if query:
        search_term = f"%{query}%"
        base_query = base_query.filter(
            db.or_(
                Cachorro.nome.ilike(search_term),
                Cachorro.proprietario.ilike(search_term)
            )
        )
    
    pagination = base_query.order_by(Cachorro.nome.asc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False
    )
    
    return render_template('index.html', pagination=pagination, query=query)

@app.route('/adicionar', methods=['GET', 'POST'])
def adicionar():
    form = CachorroForm()
    if form.validate_on_submit():
        foto_filename = 'default_pet.png'
        if form.foto.data:
            foto_filename = save_picture(form.foto.data)

        novo_cachorro = Cachorro(
            nome=form.nome.data,
            data_nascimento=form.data_nascimento.data,
            genero=form.genero.data,
            proprietario=form.proprietario.data,
            classificacao=form.classificacao.data,
            castrado=form.castrado.data,
            grau_energia=form.grau_energia.data,
            reativo_caes=form.reativo_caes.data,
            reativo_pessoas=form.reativo_pessoas.data,
            restricao_alimentos=form.restricao_alimentos.data,
            gosta_contato=form.gosta_contato.data,
            responde_estimulos=form.responde_estimulos.data,
            
            freq_segunda=form.freq_segunda.data,
            freq_terca=form.freq_terca.data,
            freq_quarta=form.freq_quarta.data,
            freq_quinta=form.freq_quinta.data,
            freq_sexta=form.freq_sexta.data,
            freq_sabado=form.freq_sabado.data,
            freq_domingo=form.freq_domingo.data,
            duracao_passeio=form.duracao_passeio.data,
            grupo_passeio=form.grupo_passeio.data,
            
            passeia_na_praca=form.passeia_na_praca.data,
            enriquecimento_ambiental=form.enriquecimento_ambiental.data,
            
            # --- CAMPO MODIFICADO ---
            atividade_mental_descricao=form.atividade_mental_descricao.data,
            
            presencas=form.presencas.data,
            foto_perfil=foto_filename
        )
        db.session.add(novo_cachorro)
        db.session.commit()
        flash('Cachorro cadastrado com sucesso!', 'success')
        return redirect(url_for('index'))
    return render_template('form_cachorro.html', form=form, titulo='Adicionar Cachorro')

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar(id):
    cachorro = Cachorro.query.get_or_404(id)
    form = CachorroForm(obj=cachorro)
    
    if form.validate_on_submit():
        cachorro.nome = form.nome.data
        cachorro.data_nascimento = form.data_nascimento.data
        cachorro.genero = form.genero.data
        cachorro.proprietario = form.proprietario.data
        cachorro.classificacao = form.classificacao.data
        cachorro.castrado = form.castrado.data
        cachorro.grau_energia = form.grau_energia.data
        cachorro.reativo_caes = form.reativo_caes.data
        cachorro.reativo_pessoas = form.reativo_pessoas.data
        cachorro.restricao_alimentos = form.restricao_alimentos.data
        cachorro.gosta_contato = form.gosta_contato.data
        cachorro.responde_estimulos = form.responde_estimulos.data
        
        cachorro.freq_segunda = form.freq_segunda.data
        cachorro.freq_terca = form.freq_terca.data
        cachorro.freq_quarta = form.freq_quarta.data
        cachorro.freq_quinta = form.freq_quinta.data
        cachorro.freq_sexta = form.freq_sexta.data
        cachorro.freq_sabado = form.freq_sabado.data
        cachorro.freq_domingo = form.freq_domingo.data
        cachorro.duracao_passeio = form.duracao_passeio.data
        cachorro.grupo_passeio = form.grupo_passeio.data
        
        cachorro.passeia_na_praca = form.passeia_na_praca.data
        cachorro.enriquecimento_ambiental = form.enriquecimento_ambiental.data
        
        # --- CAMPO MODIFICADO ---
        cachorro.atividade_mental_descricao = form.atividade_mental_descricao.data
        
        cachorro.presencas = form.presencas.data
        
        if form.foto.data:
            if cachorro.foto_perfil != 'default_pet.png':
                old_foto_path = os.path.join(app.config['UPLOAD_FOLDER'], cachorro.foto_perfil)
                if os.path.exists(old_foto_path):
                    os.remove(old_foto_path)
            cachorro.foto_perfil = save_picture(form.foto.data)

        db.session.commit()
        flash('Dados do cachorro atualizados!', 'success')
        return redirect(url_for('index'))
    
    return render_template('form_cachorro.html', form=form, titulo='Editar Cachorro', cachorro=cachorro)

@app.route('/deletar/<int:id>', methods=['POST'])
def deletar(id):
    cachorro = Cachorro.query.get_or_404(id)
    
    if cachorro.foto_perfil != 'default_pet.png':
        foto_path = os.path.join(app.config['UPLOAD_FOLDER'], cachorro.foto_perfil)
        if os.path.exists(foto_path):
            os.remove(foto_path)
            
    db.session.delete(cachorro)
    db.session.commit()
    flash('Cachorro removido com sucesso.', 'info')
    return redirect(url_for('index'))

# --- ROTA DO CRONOGRAMA ---
@app.route('/cronograma')
def cronograma():
    dias_semana = {
        'segunda': {'nome_exibido': 'Segunda-feira', 'filtro_db': Cachorro.freq_segunda},
        'terca': {'nome_exibido': 'Terça-feira', 'filtro_db': Cachorro.freq_terca},
        'quarta': {'nome_exibido': 'Quarta-feira', 'filtro_db': Cachorro.freq_quarta},
        'quinta': {'nome_exibido': 'Quinta-feira', 'filtro_db': Cachorro.freq_quinta},
        'sexta': {'nome_exibido': 'Sexta-feira', 'filtro_db': Cachorro.freq_sexta},
    }
    
    cronograma_final = {}

    for dia_key, dia_info in dias_semana.items():
        cachorros_do_dia = Cachorro.query.filter(dia_info['filtro_db'] == True).order_by(Cachorro.nome.asc()).all()
        
        categorias = {
            'passeio_alta_praca': [],
            'passeio_alta_rua': [],
            'passeio_media_praca': [],
            'passeio_media_rua': [],
            'passeio_baixa_praca': [],
            'passeio_baixa_rua': [],
            'atividade_mental': [],
            'enriquecimento_ambiental': []
        }
        
        for cao in cachorros_do_dia:
            # Lógica dos Passeios
            if cao.grau_energia == 'A':
                if cao.passeia_na_praca:
                    categorias['passeio_alta_praca'].append(cao)
                else:
                    categorias['passeio_alta_rua'].append(cao)
            elif cao.grau_energia == 'M':
                if cao.passeia_na_praca:
                    categorias['passeio_media_praca'].append(cao)
                else:
                    categorias['passeio_media_rua'].append(cao)
            elif cao.grau_energia == 'B':
                if cao.passeia_na_praca:
                    categorias['passeio_baixa_praca'].append(cao)
                else:
                    categorias['passeio_baixa_rua'].append(cao)
            
            # --- LÓGICA MODIFICADA ---
            # Verifica se o campo de texto tem algo escrito
            if cao.atividade_mental_descricao and cao.atividade_mental_descricao.strip() != "":
                categorias['atividade_mental'].append(cao)
                
            if cao.enriquecimento_ambiental:
                categorias['enriquecimento_ambiental'].append(cao)
        
        cronograma_final[dia_key] = {
            'nome_exibido': dia_info['nome_exibido'],
            'categorias': categorias
        }

    return render_template('cronograma.html', cronograma=cronograma_final)


# Para rodar a aplicação
if __name__ == '__main__':
    app.run(debug=True)