FROM dunglas/frankenphp:1-php8.5-trixie
RUN install-php-extensions pdo_mysql pcntl zip @composer
WORKDIR /app
COPY repo/laravel-php/ .
RUN composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction
COPY docker/opcache-octane.ini /usr/local/etc/php/conf.d/zz-opcache.ini
